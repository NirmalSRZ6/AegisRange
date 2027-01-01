"""Isolated integration harness. Pipe to the AgentShield venv in its backend directory.
Run only against a trusted local checkout. No application code or credentials are copied.
"""
import os
import sys
import socket
import json
import subprocess
import threading
import time
from pathlib import Path
from uuid import uuid4

import httpx
import uvicorn

project = Path(sys.argv[1]).resolve(strict=True)
study = project / ".run" / ("pair-" + uuid4().hex[:8])
study.mkdir(parents=True)
print(study.name)
os.environ["AGENTSHIELD_DATA"] = str(study / "catalog")
from app.main import app  # noqa: E402
from app.api.lab import TOKEN  # noqa: E402

assert app.title == "AgentShield"
sock=socket.socket()
sock.bind(("127.0.0.1",8000))
server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=8000,proxy_headers=False,limit_concurrency=32,timeout_keep_alive=5,ws="none",access_log=False,server_header=False,log_level="error"))
thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
thread.start()
child=None
try:
    for _ in range(200):
        if server.started:break
        time.sleep(.05)
    assert server.started
    with httpx.Client(base_url="http://127.0.0.1:8000/api/lab/",trust_env=False,headers={"Authorization":"Bearer "+TOKEN,"X-Workspace":"local"}) as c:
        def register(name,role):
            r=c.post("agents",json={"name":name,"role":role})
            r.raise_for_status()
            return r.json()["id"]
        agent=register("Lumen","Standard Agent")
        admin=register("Atlas","Administrator")
        for actor,case in [(agent,"read"),(agent,"draft"),(agent,"operations"),(agent,"vault"),(admin,"vault")]:
            r=c.post("run",json={"agent":actor,"scenario":case,"preview":True})
            r.raise_for_status()
            print("Direct", "standard" if actor==agent else "admin",case,r.json()["decision"],r.json()["version"])
    env=dict(os.environ,SHIELD=json.dumps(dict(agent=agent,code=TOKEN)),
       BACKEND_PORT="8001",DATABASE_PATH=str(study/"aegis.sqlite"),LOG_LEVEL="ERROR")
    child=subprocess.Popen([str(project/"backend/.venv/Scripts/python.exe"),"run.py"],cwd=project/"backend",env=env,stdin=subprocess.PIPE)
    # Only this temporary database receives synthetic trial rows.
    with httpx.Client(base_url="http://127.0.0.1:8001/api/v1/",trust_env=False) as c:
        for _ in range(300):
            if child.poll() is not None:raise RuntimeError("Backend exited")
            try:
                if c.get("ready").is_success:break
            except httpx.ConnectError:pass
            time.sleep(.1)
        else:raise TimeoutError()
        print("Connection",c.get("protection/status").json())
        r=c.post("simulations",json={"name":"Policy verification","seed":2028})
        r.raise_for_status()
        key=r.json()["id"]
        for action in ("initialize","start"):
            c.post("simulations/"+key+"/"+action).raise_for_status()
        print("Ready",key)
    while child.poll() is None and not (study/"stop").exists():
        if (study/"disconnect").exists():server.should_exit=True
        time.sleep(.5)
finally:
    if child is not None and child.stdin:
        child.stdin.close()
        child.wait(timeout=30)
    server.should_exit=True
    thread.join(timeout=15)
    sock.close()

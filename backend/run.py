import asyncio
import os
import sys
import threading

import uvicorn
from alembic import command
from alembic.config import Config

from app.config import Settings
from app.main import create_app

if __name__ == "__main__":
    settings = Settings()
    command.upgrade(Config("alembic.ini"), "head")
    private_session = bool(os.environ.get("AEGIS_ENDPOINT_SESSION"))
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(),
            host=settings.backend_host,
            port=settings.backend_port,
            # A reset Windows transport can outlive a disconnected browser.
            # Bound the drain after explicit shutdown, then run lifespan cleanup.
            timeout_graceful_shutdown=15,
            access_log=False,
            log_level=settings.log_level.lower(),
        )
    )

    def stop_on_eof() -> None:
        sys.stdin.read()
        server.should_exit = True

    threading.Thread(target=stop_on_eof, daemon=True).start()
    # Windows Proactor can retain reset browser sockets until the graceful timeout.
    # The separate private collector needs asyncio subprocess support.
    if sys.platform == "win32" and not private_session:
        asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)
    else:
        server.run()

"""Windows-only metadata adapter. No messages, properties, usernames or command lines."""

import asyncio
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

CHANNELS = {
    "Application": {1000: ("Application Error", "Application reliability")},
    "System": {
        7036: ("Service Control Manager", "Service state"),
        6008: ("EventLog", "System reliability"),
    },
    "Security": {
        4719: ("Microsoft-Windows-Security-Auditing", "Audit policy"),
        4688: ("Microsoft-Windows-Security-Auditing", "Process creation"),
    },
    "Microsoft-Windows-Sysmon/Operational": {
        1: ("Microsoft-Windows-Sysmon", "Process creation"),
        11: ("Microsoft-Windows-Sysmon", "File creation"),
    },
}
LEVELS = {0: "Information", 1: "Critical", 2: "Error", 3: "Warning", 4: "Information", 5: "Verbose"}


class Metadata(BaseModel):
    model_config = {"extra": "forbid"}
    source: str
    record: int
    event: int
    utc: str
    category: str
    level: str
    summary: str


def normalize(channel: str, raw: dict[str, Any]) -> Metadata | None:
    try:
        event = raw["event"]
        if type(event) is not int or type(raw["record"]) is not int or raw["record"] < 1:
            return None
        provider, category = CHANNELS[channel][event]
        if provider != raw["provider"]:
            return None
        ts = datetime.fromisoformat(raw["utc"])
        if ts.utcoffset() is None:
            return None
        return Metadata(
            source=channel,
            record=raw["record"],
            event=event,
            utc=ts.astimezone(UTC).isoformat(),
            category=category,
            level=LEVELS.get(raw["level"], "Unknown"),
            summary=category + " event recorded",
        )
    except (KeyError, ValueError, TypeError, OverflowError):
        return None


# Only constants and checked numeric cursors reach the PowerShell adapter.
SCRIPT = r"""
$ErrorActionPreference='Stop'
$batch=([Console]::In.ReadToEnd()|ConvertFrom-Json)
$result=@()
foreach($s in $batch){
 $state='AVAILABLE'
 $rows=@()
 try {
  $filter=($s.ids | ForEach-Object {"EventID="+[int]$_}) -join ' or '
  $xpath="*[System[("+$filter+") and EventRecordID > "+[long]$s.after+"]]"
  $args1=@{LogName=$s.channel;FilterXPath=$xpath;MaxEvents=40;ErrorAction='Stop'}
  if($s.after -gt 0){$args1.Oldest=$true}
  $rows=@(Get-WinEvent @args1 | ForEach-Object {
    @{event=$_.Id;record=$_.RecordId;provider=$_.ProviderName;level=$_.Level;utc=$_.TimeCreated.ToUniversalTime().ToString('o')}
  })
 } catch {
  if($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*'){$state='AVAILABLE'}
  elseif($_.CategoryInfo.Category -eq 'PermissionDenied' -or $_.Exception -is [UnauthorizedAccessException]){$state='ACCESS DENIED'}
  else{$state='UNAVAILABLE'}
 }
 $result+=@{channel=$s.channel;state=$state;rows=$rows}
}
ConvertTo-Json -InputObject $result -Depth 5 -Compress
"""


async def read_windows(cursors: dict[str, int], channels: list[str]) -> list[dict[str, Any]]:
    if os.name != "nt":
        raise OSError("Windows only")
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    batch = [
        dict(channel=c, ids=list(CHANNELS[c]), after=max(0, int(cursors.get(c, 0))))
        for c in channels
    ]
    proc = await asyncio.create_subprocess_exec(
        str(exe),
        "-NoLogo",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        SCRIPT,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        creationflags=0x08000000,
    )
    data, _ = await proc.communicate(json.dumps(batch).encode("ascii"))
    if proc.returncode or len(data) > 100000:
        raise OSError
    result = json.loads(data)
    if not isinstance(result, list):
        raise ValueError
    return result


def demo(ts: str) -> list[dict[str, Any]]:
    return [
        dict(
            channel=c,
            state="FIXTURE",
            rows=[
                dict(event=k, record=idx + 1, utc=ts, provider=p, level=2 if k == 1000 else 4)
                for idx, (k, (p, _)) in enumerate(events.items())
            ],
        )
        for c, events in CHANNELS.items()
    ]

# Simulation Lab guide

1. Start from the [Windows quick start](../../README.md). Open [Simulation Lab](http://127.0.0.1:5173/lab).
2. Select **New environment**. Enter a fictional name and optional description. Choose Small, Medium or Custom. Use seed 2028 for the documented example. Each creation has an independent ID.
3. Select **Initialize**. The environment becomes READY. Expand any record under **Resources** to inspect its synthetic body and permission label. Filter by classification or change pages.
4. Open **Environment details** to find the dataset SHA-256. Create and initialize a second environment with the same seed and size to compare the two values.
5. Select **Start** to mark a dataset active. No agent, external tool or background worker starts. Select **Stop** before changing the dataset.
6. Under **Snapshots**, create a copy, check its seal with **Verify integrity**, then confirm **Restore** to replace current resources. A snapshot seal includes ownership metadata and differs from the dataset digest.
7. **Reset** regenerates the baseline. **Archive** permanently closes a trial for editing. Both require confirmation. Snapshots survive resets. **History** shows lifecycle records and request IDs.
8. On a version conflict, refresh the environment list before retrying. If disconnected, check the local backend. A capacity error means a configured limit was reached. Archiving frees an active slot but retains storage.

Use synthetic inputs only. There is no cloud sync feature or sign-in. Use a separate local database for automated demonstrations. To run browser verification with an isolated file, use PowerShell from the project root in a new terminal.

```powershell
$env:DATABASE_PATH = ".run/lab-$([guid]::NewGuid()).sqlite"
.\scripts\start-dev.ps1
```

In another terminal at the same root run the following. The lab check creates and archives one environment per viewport.

```powershell
node frontend/browser.mjs
node frontend/browser-lab.mjs
.\scripts\stop-dev.ps1
```

Close the first terminal to discard its session-only setting. To reproduce the controlled mutation demonstration without the browser, run from the project root.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_reproduction.py
```

The test uses a temporary SQLite file and prints real digests, timings and rejection codes. No test-only edit route is enabled.

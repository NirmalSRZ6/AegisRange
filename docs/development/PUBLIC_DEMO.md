# Interactive synthetic demonstration

[Open the interactive demo](https://aegisrange.onrender.com/) · [Research results](https://aegisrange.onrender.com/#research) · [Verify the extract](https://aegisrange.onrender.com/#integrity) · [Source](https://github.com/NirmalSRZ6/AegisRange)

Render serves the static files over HTTPS. Automatic deployments are off. Build minutes and outbound traffic count against [included usage](https://render.com/docs/static-sites). Review usage before rebuilding and keep the site within the free allowance.

From a [prepared Windows checkout](CLEAN_INSTALLATION.md) run `.\scripts\start-demo.ps1`. Open [the viewer](http://127.0.0.1:8173/). Stop with `.\scripts\stop-dev.ps1` in a second terminal in the same checkout. This stop signal is shared by launchers at the same root. The viewer binds numeric loopback only. See [publication status](PHASE14.md) for hosted verification.

| Capability | Local research | Viewer | Recorded result |
|---|---|---|---|
| Data | Private local SQLite and generated fixtures | Fixed public JSON projection | Frozen observations, no runtime dependency |
| Cases | 25 configurations, eligible live modes | Five searchable extracts, 10 operations, 3 blocked and 7 alerts | SCN-009, 001, 019, 022 and 010 from Phase 13 captures |
| Investigation | Collection verification and optional local inference | Step, play, pause, inspect references and reset | Two recorded suggestions from Qwen, labelled experimental |
| Research | Local training, evaluation, benchmarks | Read-only error counts | Three detectors on sessions-1-34833 |
| Integrity | Per-item and collection checks | SHA-256 of the downloaded bytes | Detects a mismatch against the app digest, no signature |
| Reports | Case-specific exports | One fixed JSON attachment | Same public extract as the viewer |
| Integrations | Optional installed providers and separately gated endpoint features | Unavailable | No status probe |

Choose Vault access, step to the alert and follow operation 80. Switch to Busy reader for the detector example. Research results shows the cost of the false-positive trade-off. Integrity shows the digest. Reset discards page, search, case, cursor and playback state. Reload is also a fresh session. The timeline selects recorded frames at a fixed playback interval. It does not execute a simulation.

## Static distribution

From the repository root with Node 24, run `npm ci --prefix frontend --no-fund --no-audit` then `npm --prefix frontend run build:static`. Serve **only** frontend/dist-public. Its allowlist is index.html, mark.svg, showcase.js, showcase.css, sample.json, report.json and notices.txt. The two JSON files are byte-identical. The packager checks the pinned recording digest and rejects unknown output files. No application environment file is needed.

Test locally with `py -3.12 -m http.server 8174 --bind 127.0.0.1 --directory frontend/dist-public`. In another terminal run `node frontend/browser-demo.mjs http://127.0.0.1:8174/`. Stop the file server with Ctrl+C. The static site uses #cases, #research and #integrity fragments. No server rewrites are needed. The HTML restricts connections to the same origin and suppresses referrers. Only an explicit source link opens GitHub. The app adds no analytics or durable visitor state. Hosting infrastructure may retain request logs.

## Local FastAPI viewer boundary and verification

The separate production build is written under .run/showcase with publicDir and envDir disabled. Only demo.html, the compiled script and CSS, and mark.svg can be served as UI assets. The server verifies a pinned digest and reads the bounded recordings file at startup. GET /sample.json and /report.json serve its bytes. No path supplied by a request is opened. Queries, mutation methods and request bodies are rejected. No OpenAPI, tool, websocket, upload, endpoint, policy, training, database or inference implementation is registered. Browser policy restricts connections to self. Concurrency is bounded at 24. There are no analytics, cookies, accounts or persistent demo edits.

Run backend/tests/test_showcase.py through the normal suite and `node frontend/browser-demo.mjs` with just the viewer running. Edge checked the three views at ten sizes, exercise of the controls, 8 GET/POST rejection pairs, downloaded hash and a damaged response. Repeated with no Ollama or research listeners. The backend suite checks 11 research paths, static omissions, projection fields, CSP and database non-creation. A malicious server could replace both the page and digest. The host and build chain must be trusted. A future host would need separate review of its artifact, network policy, rate limiting, TLS, logs and resource limits. Never deploy the full checkout or the research app as the demo.

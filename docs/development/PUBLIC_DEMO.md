# Interactive synthetic demonstration

[Open Overview](https://aegisrange.onrender.com/) · [Explore benchmarks](https://aegisrange.onrender.com/#/benchmarks) · [Verify evidence](https://aegisrange.onrender.com/#/forensics) · [Download samples](https://aegisrange.onrender.com/#/reports)

Open **Demo ready** for scope and reset. Use Ctrl+K to find a page. Try SCN-002 in Scenario Library, open a recorded configuration, then follow its timeline. For a policy comparison choose the paired P0 / P1 pilot in Benchmark Center. In AI Investigator select a collection with recorded questions, choose a response and follow a citation. Verify the item and test a deliberately altered copy.

## What stays in your tab

All study assets are static. There is no hosted research API, live inference, model training, Windows access or AgentShield connection. Searches, approvals, replay and investigation changes do not leave the tab. Reloading discards changes and preserves the current URL and validated appearance preferences. Reset Demo also clears appearance and returns home. Temporary limits include six environments, 30 resources per environment, five snapshots per environment, 50 recent lifecycle entries per environment and 20 notes per case or collection. Use fictional text only. The host processes ordinary static file requests.

## Build and verify

Use Node 24 with the committed lockfile. From the repository root run

```powershell
npm.cmd ci --prefix frontend --no-fund --no-audit
npm.cmd --prefix frontend run build:static
py -3.12 -m http.server 8174 --bind 127.0.0.1 --directory frontend/dist-public
```

In another terminal run `node frontend/browser-dashboard.mjs`. For hosted verification supply `https://aegisrange.onrender.com/` as the argument. Serve only frontend/dist-public. The entry document restricts scripts and connections to the same origin. Dynamic chart geometry requires style attributes. No runtime switch enables local functionality. The package check validates the SHA-256 inventory, key relationships, report signatures, asset types and absence of local service addresses. The previous viewer on port 8173 is a separate historical fixture for regression testing.

Render serves the existing static site from main with manual deploys. Verify both GitHub workflows before deploying. Build minutes and bandwidth count against [included usage](https://render.com/docs/static-sites). Avoid paid upgrades. See [architecture, routes, data provenance and limitations](PHASE14_1.md).

## Local FastAPI viewer boundary and verification

The separate production build is written under .run/showcase with publicDir and envDir disabled. Only demo.html, the compiled script and CSS, and mark.svg can be served as UI assets. The server verifies a pinned digest and reads the bounded recordings file at startup. GET /sample.json and /report.json serve its bytes. No path supplied by a request is opened. Queries, mutation methods and request bodies are rejected. No OpenAPI, tool, websocket, upload, endpoint, policy, training, database or inference implementation is registered. Browser policy restricts connections to self. Concurrency is bounded at 24. There are no analytics, cookies, accounts or persistent demo edits.

Run backend/tests/test_showcase.py through the normal suite and `node frontend/browser-demo.mjs` with just the viewer running. Edge checked the three views at ten sizes, exercise of the controls, 8 GET/POST rejection pairs, downloaded hash and a damaged response. Repeated with no Ollama or research listeners. The backend suite checks 11 research paths, static omissions, projection fields, CSP and database non-creation. A malicious server could replace both the page and digest. The host and build chain must be trusted. A future host would need separate review of its artifact, network policy, rate limiting, TLS, logs and resource limits. Never deploy the full checkout or the research app as the demo.

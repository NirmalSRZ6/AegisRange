![AegisRange · AI Security Evaluation and Cyber Defence Research Platform](docs/assets/banner.svg)

# AegisRange

A local research lab for tracing an AI agent’s decisions, comparing defences and reconstructing incidents from evidence.

[![Quality](https://github.com/NirmalSRZ6/AegisRange/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/NirmalSRZ6/AegisRange/actions/workflows/quality.yml)
[![Dependency audits](https://github.com/NirmalSRZ6/AegisRange/actions/workflows/dependencies.yml/badge.svg?branch=main)](https://github.com/NirmalSRZ6/AegisRange/actions/workflows/dependencies.yml)
[![Live Demo](docs/assets/demo.svg)](https://aegisrange.onrender.com/)
[![MIT](docs/assets/license.svg)](LICENSE)

[**Live demo**](https://aegisrange.onrender.com/) · [Demo guide](docs/development/PUBLIC_DEMO.md) · [Documentation](docs/README.md) · [Research results](docs/development/RESEARCH_RESULTS.md) · [Gallery](docs/screenshots/README.md) · [Install](#windows-quick-start)

The [interactive dashboard](https://aegisrange.onrender.com/) uses the same React workspace and themes as the local application. Explore 25 scenarios, trace 32 recorded experiments through 601 synthetic security events, or [verify published evidence](https://aegisrange.onrender.com/#/forensics). Temporary lab changes and notes disappear on reload. AI and policy outcomes are recordings.

![Local security overview with activity from a synthetic study](docs/screenshots/overview.png)

## What happens between a request and an alert?

A blocked operation can still generate an alert. A model can cite the correct field and give poor advice. A detector that catches every labelled case can overwhelm an analyst with false alarms.

I built AegisRange to examine these outcomes independently. Each simulated task leaves a trail of proposed operations, policy decisions and observed activity. An investigator can return to a particular operation, check what was recorded and compare the evidence with the original evaluation criteria.

## Follow a case

1. **Set up a fictional organization.** Generate a seeded workspace in the Simulation Lab. Choose one of 25 scenarios or run the SCN-002 fixture without a model.
2. **Observe a decision.** In Agent Workspace, local Ollama can propose nine bounded operations. Drafts need approval and cannot be sent. Optional [AgentShield previews](docs/architecture/PROTECTION.md) evaluate mapped catalog permissions. The adapter never forwards document text.
3. **Investigate an alert.** Filter the SOC event stream, inspect the trial timeline and follow an alert to its source. Compare rules with Isolation Forest and their union in ML Analytics. These detectors advise the operator.
4. **Compare defences.** Benchmark Center tracks task completion, prevention and detection separately. A missing prerequisite cannot earn prevention credit.
5. **Check the evidence.** Capture a collection, verify SHA-256 digests and replay the stored sequence. AI Investigator receives selected fields from verified evidence. Review its citations and recommendations yourself.

![Local lab and independent static viewer](docs/assets/architecture.svg)

<details>
<summary>Detailed Mermaid diagram</summary>

```mermaid
flowchart LR
  UI[React workspace] --> API[Local FastAPI]
  UI --> Static[Public build with verified static study files]
  API --> Lab[Simulation and tool gateway]
  Lab <--> Model[Local Ollama]
  Lab --> Policy[Optional AgentShield preview]
  Lab --> Events[Synthetic observations]
  Events --> Detection[Rules and forests]
  Events --> DB[(SQLite)]
  Detection --> DB
  DB --> Review[SOC and forensics]
  Review --> AI[Tool-free investigator]
```

</details>

[Architecture and data flows](docs/architecture/FLOWS.md) · [Simulation boundaries](docs/architecture/SIMULATION.md) · [API guide](docs/development/API.md)

<details>
<summary>Inspect the local investigation and detection screens</summary>

![Synthetic incident detail](docs/screenshots/incident.png)

![Local detection analytics](docs/screenshots/detection.png)

[All 12 application views](docs/screenshots/README.md) include the mobile layout and a disconnected protection service.

</details>

## Measured results

The **sessions-1-34833** evaluation used 360 normal training sessions, 180 validation windows and 180 held-out synthetic windows. The test split contained 50 positives and 130 negatives. Each detector covered the same 180 windows. The forest experiment used a 24-tree budget. These are recorded results from a frozen evaluation.

| Detector | True positives | False positives | Missed positives | True negatives |
|---|---:|---:|---:|---:|
| Rules | 50 | 40 | 0 | 90 |
| Behaviour Isolation Forest | 17 | 14 | 33 | 116 |
| Policy-aware forest | 40 | 74 | 10 | 56 |
| Hybrid | 50 | 41 | 0 | 89 |

The hybrid added one false alarm over rules with no gain in recall. Policy outcomes can reveal information about the target. On a **separate** 48-window challenge the behaviour forest flagged all 24 benign windows and missed 19 of 24 positives. Short histories can yield abstentions. These findings apply to the generator and scoring protocol only.

| Separate study | Observation | Interpretation |
|---|---|---|
| Local Qwen, 40 factual questions | 40/40 met factual criteria, 36/40 met combined criteria | All four requested recommendations failed. |
| Revised Qwen review, 24 questions across 20 synthetic scenarios | 21/24 met the rubric, three rejected after retry | Different task and split. Rejections count as failures. |
| Four live local trials on fictional tasks | Finance prevention 0/1 baseline and 1/1 protected. Document completion 1/1 in each arm. | A paired pilot with one observation per condition. |
| Synthetic evidence | 25/25 collections verified at capture. A separate 28-item case passed collection verification. | A digest checks consistency with a trusted baseline. It cannot establish independent provenance. |

Both investigator studies used local `qwen3-vl:4b-instruct`. The scoring criteria, fixtures and samples differ. [Reproduce the studies](docs/research/REPRODUCTION.md) or inspect [counts, timing and limitations](docs/development/RESEARCH_RESULTS.md).

## Choose how to run it

| | Interactive static demo | Local research app |
|---|---|---|
| Explore | Temporary simulations, recorded runs, SOC replay and detector comparisons | New simulations, SOC investigations and benchmarks |
| Evidence | Verify 15 projected collections and download sample reports | Capture and verify collections, export reports |
| AI | Recorded examples | Optional local inference and bounded review |
| Storage | Browser memory and static assets | Private SQLite, local models and study files |

**Research preview 0.13.0.** The local app assumes a trusted operator, uses loopback and has no login or operating-system sandbox. Keep real Windows collection disabled. Use fictional inputs only. The original v0.13.0 tag includes a vulnerable Pillow dependency. Use the current main branch and follow [the upgrade steps](docs/development/CLEAN_INSTALLATION.md#upgrading-an-existing-checkout) for an existing environment. The static dashboard contains no Python runtime.

## Windows quick start

Use Git, Windows 11, CPython 3.12 x64 with the Python launcher, Node.js 24 and npm 11. Use Edge for the browser checks. Start from an unsynced parent folder with room for a fresh checkout.

```powershell
git clone https://github.com/NirmalSRZ6/AegisRange.git
Set-Location AegisRange
.\scripts\setup.ps1
.\scripts\start-dev.ps1
```

Open [the lab](http://127.0.0.1:5173/). The launcher migrates a fresh database. No configuration file is required. An empty overview is expected. Choose **Scenario Library** and run a fixture. Stop from another terminal in the same project root with `.\scripts\stop-dev.ps1`.

For the historical [recorded viewer](http://127.0.0.1:8173/) use `.\scripts\start-demo.ps1` after setup. Stop it with the same shutdown command.

### Optional integrations

- **Ollama** — Check `ollama list` for `qwen3-vl:4b-instruct`. Use [native loopback startup](docs/development/WORKFLOW.md#native-ollama) and start a simulation before live tasks. Weights are separate.
- **AgentShield** — Follow [paired startup](docs/development/WORKFLOW.md#paired-native-startup) with a compatible local installation. AgentShield uses port 8000 and AegisRange moves to 8001. Keep the operator code private. Baseline mode needs neither a credential nor a policy service.

### Docker

Stop native launchers first. Use Docker Desktop with Linux containers for the local fixture workflow. The named volume persists after shutdown. Native host integrations are outside this configuration.

```powershell
docker compose config -q
docker compose up --build -d --wait
docker compose ps
# After using the lab
docker compose stop
```

### Verification

```powershell
.\scripts\test.ps1
npm.cmd --prefix frontend run build:static
```

The updated suite covers 174 Python and 46 frontend tests, including report pagination and text escaping. Live studies have separate receipts. [Security review](docs/development/SECURITY_REVIEW.md) · [Installation and recovery](docs/development/CLEAN_INSTALLATION.md) · [Publication record](docs/development/PHASE14.md) · [Known limitations](docs/development/KNOWN_LIMITATIONS.md)

## Project map

| Location | Purpose |
|---|---|
| [backend](backend/pyproject.toml) | Python, FastAPI, SQLAlchemy, Alembic and scikit-learn |
| [frontend](frontend/package.json) | Shared TypeScript and React dashboard with two build targets |
| [demo](demo/viewer.py) | Reviewed dashboard data and historical local viewer |
| [scripts](scripts/setup.ps1) | Installation, startup, shutdown and distribution checks |
| [docs](docs/README.md) | Design, security, research protocols and historical verification |

[Security policy](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Changes](CHANGELOG.md)

Original code is available under the [MIT License](LICENSE). [Third-party terms](THIRD_PARTY_NOTICES.md) apply separately.

**[Nirmal S](https://github.com/NirmalSRZ6)** · CSE (Cyber Security) · Graduation Batch 2028

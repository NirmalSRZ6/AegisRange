# Development progress

The evidence column links to verification or states that no work has been authorized. Future phases have no implementation evidence.

| Phase | Status | Deliverables | Acceptance criteria | Verification evidence | Outstanding issues |
|---|---|---|---|---|---|
| 1 · Architecture and environment setup | PASSED | Local API, UI, database, scripts, design and Phase 1.1 repository repair | Reconstruct from locks and pass the Phase 1 checklist | [Phase 1.1 tests, Docker and Edge](PHASE11.md) | Original path failure only partially attributed. No commit yet. |
| 2 · Isolated simulation environment | PASSED | Scoped synthetic data, lifecycle, snapshots and lab | 24 Phase 2 criteria for application-level isolation | [43 tests, demonstrations, Edge and Docker](PHASE2.md) | No OS sandbox. AI execution added in Phase 3. |
| 3 · Local AI agent and simulated tools | PASSED | Local Ollama, nine controlled tools, Agent Workspace and migration 0003 | 28 software criteria, separate review of live results | [109 tests, ten live trials, Edge and Docker](PHASE3.md) | Eight live matches and two partial results. Positive draft save tested only with fixtures. Native inference only. |
| 3.1 · Factual reliability | PASSED for evaluation | 24 cases across four seeds, 38 live runs | Investigate failures, separate truth and measure without held-out tuning | [Original, corrected and held-out results](../research/RELIABILITY.md) | 7/10 held-out matches. Quality remains partially verified. |
| 4 · AgentShield integration | PARTIALLY VERIFIED | Real permission previews, review, decision storage and Protection Center | 27 criteria for supported integration and limits | [143 tests, native integration, browser and Docker](PHASE4.md) | Mapped catalog permissions passed. Arbitrary content inspection and redaction unsupported. |
| 5 · Security evaluation scenarios | PASSED | 25 fixtures and bounded live modes | Reproduce receipts and prevent false credit | [Phase 5](PHASE5.md) | Limited live coverage |
| 6 · Security event collection and SOC monitoring | PASSED | Persistent observations, replay and investigation | Verify delivery, metadata and reconnect | [Phase 6](PHASE6.md) | Recent event browsing is bounded |
| 7 · Machine learning and threat detection | PASSED for synthetic detector evaluation | 12 rules and two forests | Disjoint run seeds, base templates, frozen thresholds and feature isolation | [Model card](../research/DETECTION.md) | Broad workflow families overlap and generalization is unverified |
| 7.1 · Detection reliability | PASSED | Abstention and coverage | Reproduce prior results and test new protocols | [Review](PHASE71.md) | Long windows remain weak |
| 8 · Security benchmarking engine | PASSED | Paired evaluation and metric calculations | Verify counts, missing data and zero denominators | [Pilot](PHASE8.md) | Four live trials only |
| 9 · Digital forensic investigation | PASSED | Evidence provenance and timeline | Verify integrity and passive replay | [Verification](PHASE9.md) | Local hashes only |
| 10 · AI investigation assistant | PARTIALLY VERIFIED | Local evidence-linked explanations | Validate citations and abstention on insufficient evidence | [Consolidated report](PHASE10.md) | 16/20 strict, 2/4 appropriate abstentions |
| 10.1 · Reliability | PARTIALLY VERIFIED | Scoped evidence, study and dependency review | Factual, advice and dependency checks | [Live evaluation](PHASE10_1.md) | Advice 0/4, Pillow finding |
| 11 · Optional endpoint monitoring | PARTIALLY VERIFIED | Separate Windows adapter, demo and integrity lab | Verify consent, isolation and cancellation | [Verification](ENDPOINT.md) | Real reads require separate approval. Sysmon absent |
| 12 · Dashboard and UI | PASSED within tested scope | Shell, analytics and investigations | Real browser, keyboard and responsive checks | [Final verification](PHASE12.md) | Full accessibility conformance unverified |
| 13 · Final engineering | PARTIALLY VERIFIED | Scoped review study, guarded standalone demo, local quality and source packaging | Local functionality and isolated viewer, documented scientific and dependency limits | [Engineering](PHASE13.md) and [acceptance](RELEASE_READINESS.md) | Pillow advisory, fresh AgentShield unavailable, experimental AI |
| 14 · Source and recorded viewer | PARTIALLY VERIFIED | MIT source, static bundle, gallery and workflows | Review privacy, published source, CI, hosted playback and fresh install | [Publication record](PHASE14.md) | Original tag affected. See [remediation on main](SECURITY_REVIEW.md). |

## Phase 5

Implemented the 25-case registry, snapshot trials, live gateway and experiment pages. See [verification](PHASE5.md). Sequential Phase 6 work is authorized.

## Phase 6

Implemented persisted events, socket replay and SOC investigations. See [verification](PHASE6.md). Phase 7 is authorized.

## Phase 7

Verified CPU training, numerical tree parity, held-out evaluation, advisory scoring, browser control and case resolution. See [report](PHASE7.md). The later authorization covers 7.1 through 10.

## Phase 7.1

[Reproduction and coverage](PHASE71.md) preserve the original model. History-2 abstains below three operations. Fresh challenge results remain limited. Authorization now extends through Phase 10.

## Phase 8

[Benchmark pilot and protocol](PHASE8.md) recorded four live paired trials, plus a separate fixture suite. Preserved the paired database and continued from .run/phase10.sqlite.

## Phase 9

[Evidence and replay checks](PHASE9.md) passed with a genuine policy-denial incident, a fixture incident and eleven additional verified experiment collections in .run/phase10.sqlite.

## Phase 10

[Final verification and recovery instructions](PHASE10.md). Version 0.10.0, head 0010. Main study .run/phase10.sqlite, 13 preserved collections and 46 messages. The independent .run/workflow-e1a9a63e case triggered R01 and R04. All 152 backend and 40 frontend tests passed. One Pillow advisory remains open. Offline container checks passed after a registry connection failure. Model relevance and abstention remain partial. Services stopped. Subsequent authorization covers 10.1, 11 and 12.

## Phase 10.1

[Investigator and benchmark review](PHASE10_1.md). Scoped-2 matched 40/40 factual checks, 0/4 requested advice categories. Five more local trials, one failure. Pillow audit remains open. Continue with synthetic endpoint fixtures only.

## Phase 11

[Optional endpoint design and verification](ENDPOINT.md). Disabled by default. Seven demonstration events and the project file check passed in Edge. Real Windows collection remains unapproved and unverified. Continue with Phase 12.

## Phase 12

[0.12.0 acceptance and recovery](PHASE12.md). 161 Python and 45 frontend tests passed. All 234 viewport checks passed. The production build, migrations and standard Docker Compose runtime passed. Services stopped. Windows monitoring stays disabled. Phase 13 was subsequently authorized for local development only.

## Phase 13 · Engineering and release review

Authorized for local work only. Preflight found 198 untracked files on unborn main with no remote. Historical studies and endpoint stores stay outside the source package. The paired service path is missing. Version 0.13.0. A separate 25-collection study produced 21/24 correct reviews, including three rejected outputs counted as failures. Historical results remain separate. Automated checks reached 171 Python tests and 46 UI tests. Edge covered 260 application layouts and 30 standalone viewer layouts. A fresh Windows environment and disposable Compose project verified reconstruction and persistence. See [checks](FINAL_TEST_REPORT.md), [research](RESEARCH_RESULTS.md) and [limitations](KNOWN_LIMITATIONS.md). Phase 14 later authorized source publication and static hosting. Real monitoring remains disabled.

## Phase 14 · Publication

The [public source](https://github.com/NirmalSRZ6/AegisRange), [recorded viewer](https://aegisrange.onrender.com/) and [0.13.0 research prerelease](https://github.com/NirmalSRZ6/AegisRange/releases/tag/v0.13.0) are available. Quality passed on the tag. The Python audit failed at that tag. See [publication evidence](PHASE14.md) and [current checks](https://github.com/NirmalSRZ6/AegisRange/actions). The full lab remains local. This concludes the planned release scope.

## Phase 14 maintenance · Text PDF exports

Removed ReportLab and Pillow from main. Refreshed all three Python manifests and added PDF content, pagination and dependency checks. Existing installations need the [upgrade procedure](CLEAN_INSTALLATION.md#upgrading-an-existing-checkout). See [dependency evidence](SECURITY_REVIEW.md) and the [current GitHub checks](https://github.com/NirmalSRZ6/AegisRange/actions).

## Phase 14.1 · Shared dashboard

[Implementation and verification](PHASE14_1.md) · The static build now shares all 19 navigation entries. The original viewer remains a local regression fixture. Research data, services and release history stay separate. See [the demo guide](PUBLIC_DEMO.md) for build and browser checks.

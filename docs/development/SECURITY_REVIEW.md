# Dependency maintenance · 1 January 2027

## PDF dependency change on main

[The original audit](https://github.com/NirmalSRZ6/AegisRange/actions/runs/53095030675) reported CVE-2026-137940 in Pillow 13.0.0. The [maintainer advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) lists 13.1.0 as patched. PyPI offered 13.0.0 at review. ReportLab was the only installed consumer, used for plain text and geometric fills.

The replacement [pydyf 0.13.0](https://pypi.org/project/pydyf/0.13.0/) is a BSD-3-Clause Python PDF writer with no required runtime dependencies. Reviewed the official wheel metadata, license and string serialization. The downloaded wheel matched SHA-256 `85b28a3af8c35e6fe1415f2b3f1d6851cb3b52f53592c2cda4db9a00a8979677`. Both removed packages are absent from the runtime, development and Windows hash manifests. Requests still needs charset-normalizer in the development environment.

Only fixed fonts and drawing operators are used. Report values use literal-string escaping. The current PDF still replaces non-ASCII body text with question marks. JSON remains the exact-text export. The static demo has no PDF endpoint.

## Verification

The [test suite](../../backend/tests/test_reports.py) checks page counts, cross-reference offsets, literal escaping, long lines, stable output, repeated headers, page numbers, row order and pin agreement. Existing API fixtures exercise all three exports. [Quality](https://github.com/NirmalSRZ6/AegisRange/actions/workflows/quality.yml) also tests a non-root Linux image without network access during the smoke test. [Dependency audits](https://github.com/NirmalSRZ6/AegisRange/actions/workflows/dependencies.yml) check both Python pin sets and npm. No advisory exclusions were added.

Local verification used a new Windows Python 3.12 virtual environment with 69 hash-checked packages. The runtime manifest, development manifest and installed environment each returned no known vulnerabilities from pip-audit. pip check passed. The three synthetic API downloads each produced two A4 pages with no embedded JavaScript. Poppler rendered all six pages for review. Its local font configuration warned about Symbol and ArialUnicode. The reports use Helvetica, Helvetica-Bold and Courier. None of the rendered pages showed missing text.

See [upgrade steps](CLEAN_INSTALLATION.md#upgrading-an-existing-checkout). Prior tags, existing images and previously created virtual environments do not change automatically.

## Historical defensive review · 31 December 2026

Scope is a single trusted Windows operator, local synthetic research and a separately launched recorded viewer. This is a source and functional review. It does not certify isolation, third-party code or host security.

| Area | Observed controls and check | Boundary |
|---|---|---|
| Transport | Native loopback, numeric Compose host bindings, exact configured CORS origin, Host allowlist, browser socket Origin checks, foreign-host API test | Local clients can construct requests. Origin and Host are not authentication. Injected TestClient settings allow the test hostname. |
| Input | Typed requests, fixed operations, limits and generic responses. Guarded POST paths check origin, explicit length up to 4096 bytes and no transfer encoding. Most require the application header | No universal rate limiter or arbitrary-user boundary |
| Authorization | SQLAlchemy owner, environment, trial and collection scoping. Approval tied to exact arguments, state and expiry. Negative tests exercise foreign references, rejection, stale approvals, replay and unavailability | Local processes in the same account can reach the operator API and files |
| Policy | Authenticated preview only. Version, catalog and response checks. ALLOW, DENY and REQUIRE_APPROVAL separated from ERROR and UNAVAILABLE | No automatic downgrade to baseline. Information protection beyond the supported catalog is unavailable |
| Detection | Fixed feature contracts and bounded local workers. Checksum and compatibility validation on stored model data. No uploaded model or executable policy | Local artifact integrity relies on a trusted host. Tampering with data and digests is outside scope |
| Investigator | Verified collection, selected fields, exact source checks, constrained enums and text rendering. No executable action or automatic approval | True fields may be irrelevant. Model output is untrusted |
| Exports | Fixed filenames, attachment responses, spreadsheet formula prefixes guarded including leading whitespace. PDF uses text drawing. Checked JSON, CSV, PDF and case ZIP | Local notes and questions remain private. Only demo/recordings.json is approved as a public example |
| Logs and retention | Request IDs, route templates, status, generic errors and no access log by default. Bounded event retention, default 25,000. Independent demo and private endpoint stores | Research history, evidence and backup growth need operator review. Logical clearing cannot guarantee physical erasure |
| Endpoint | Ordinary startup has no live session code. Browser used the seven-record fixture and a project test file. No Windows log collection, Sysmon or host setup | Real collection is unverified and unauthorized |
| Viewer | Separate server and compiled entry, digest check, GET-only fixed responses, no research imports, CSP, no websockets, no arbitrary file serving | Hosting controls and adversarial public load are unverified |

### Dependencies

pip check found no broken dependencies. pip-audit over the pinned development closure with --no-deps --disable-pip reported Pillow 13.0.0, CVE-2026-137940. ReportLab 5.2.0 requires it. The [upstream advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) identifies the affected ImageMath integer operation and 13.1.0 as fixed. The [public index](https://pypi.org/project/pillow/) and pip index check at review offered through 13.0.0. No compatible patched distribution was available. No suppression, force upgrade or lock substitution. No user image ingestion or ImageMath evaluation was found in the PDF route. The recorded viewer has no PDF endpoint. Keep the audit red and recheck availability before release. When available, refresh runtime and development pins and platform hashes, rebuild both environments, repeat audits and render all report variants.

npm ls and npm audit passed. package-lock.json records registry URLs and SHA-512 for independent packages. Six optional WASI subpackages ship inside the integrity-pinned Tailwind oxide archive. They have inBundle declarations instead of independent downloads. Windows wheel hashes were exercised by setup. Dockerfiles pin Python slim, Node Alpine and unprivileged nginx Alpine by digest, use narrow build contexts, drop capabilities and disallow privilege escalation. Linux pip uses version pins without the Windows wheel hashes. No current full OS-layer vulnerability assessment or independent supply-chain attestation.

### Repository review

[Inventory](DISTRIBUTION.txt) is the source allowlist. Run `py -3.12 scripts/verify_source.py` at the root and add --staged to compare index names and contents. This local check covers path confinement, tracked filenames, selected credential formats, location and contact patterns, Markdown file references and npm origins. It never prints matching values. Three contact matches were synthetic example.org addresses in fixtures and their report. The checker recognizes the reserved example domain. Historical workstation paths were generalized and local-only evidence links made archival text. The owner attribution is intentional. Inspect Git identity visibility separately before any public release. The initial source list contains 224 files and 271 npm lock entries. The source archive excludes .git and local runtime evidence.

Manual review and pattern checks cannot prove the absence of all secrets. Keep .env, endpoint folders, the integrity fixture directory, .run, databases and sidecars, private evidence, logs, generated output, profiles, local settings and installed dependencies excluded. No external repository scanning, publication or credential transfer.

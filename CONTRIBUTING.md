# Contributing

Start with a reproducible problem or a small improvement. Discuss large changes in an issue before writing code. For a suspected vulnerability, follow [security reporting](SECURITY.md) instead.

1. Fork the repository, create a branch and follow the [Windows setup](README.md#windows-quick-start). Use a fresh local database and synthetic data.
2. Keep the typed API, migrations and React client in sync. Add a regression test. Explain any changes to thresholds, labels or denominators and preserve previous measurements.
3. Run `.\scripts\test.ps1`, `npm.cmd --prefix frontend run build:static` and `docker compose config -q`. Native Ollama, AgentShield and Windows events must remain optional.
4. Check the staged diff. Add only reviewed paths to the sorted [source inventory](docs/development/DISTRIBUTION.txt) and run `py -3.12 scripts/verify_source.py --staged`. Do not include databases, secrets, workstation paths or model files. New screenshots require privacy review and explicit allowlisting.
5. Describe the behavior, risk, evidence and known gaps in a pull request. Use [the conduct policy](CODE_OF_CONDUCT.md) during review.

For dependency changes, update the appropriate locks, document provenance and run both [dependency checks](.github/workflows/dependencies.yml). Keep the static viewer limited to the reviewed files. Do not turn it into a route to the local laboratory.

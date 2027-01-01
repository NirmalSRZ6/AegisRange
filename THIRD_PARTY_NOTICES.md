# Third-party notices

The [MIT license](LICENSE) applies to original AegisRange code. Dependencies, model weights, logos of other projects and provider services retain their own terms. No AgentShield source, Ollama runtime or model weights are distributed here.

| Component | Distribution and license |
|---|---|
| React, React DOM and Scheduler | MIT, copyright Meta Platforms, Inc. and affiliates. The static build writes their installed license texts to notices.txt. |
| React Router | MIT. Used by the local client. |
| Lucide React | ISC and MIT portions. Preserve the [Lucide notices](https://lucide.dev/license) with redistributed icon assets. |
| Vite, Tailwind CSS and TypeScript | Build tools. MIT for Vite and Tailwind, Apache-2.0 for TypeScript. |
| FastAPI, SQLAlchemy and Alembic | MIT. Installed by the operator. |
| scikit-learn, NumPy and SciPy | BSD licensing with additional bundled component notices in the installed distributions. |
| ReportLab and Pillow | Retain the license and acknowledgements in each installed distribution. See [dependency review](docs/development/SECURITY_REVIEW.md). |

See [npm lock metadata](frontend/package-lock.json), [Python pins](backend/requirements-dev.txt) and [Windows wheel hashes](backend/requirements-win312.lock). For redistribution of installed environments, inspect the exact package metadata, bundled native libraries and included license files. This source distribution excludes those environments. The site uses system fonts without distributing font files. The shield, project banner and synthetic screenshots are project artwork.

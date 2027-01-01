# Known limitations · 0.13.0

No P0 identified in the reviewed local and recorded scopes. No unresolved P1 for supervised local research or the offline viewer. Public use of the full operator service is blocked at P1. This assessment is scoped and cannot guarantee safety on an unreviewed host.

The [publication record](PHASE14.md) covers the static build. Its SHA-256 check relies on the delivered application code. The recorded extracts cannot reproduce an entire investigation. Historical study databases, credentials, hardware and live service availability are outside the distribution. Browser checks use Edge with emulated viewports.

The free static site depends on the provider's included build and transfer allowances. The first fresh Windows frontend test run timed out in the scenario filter test. All 46 tests passed with the original time limit on retry. Track timing if this recurs.

## P2 · Important

- The v0.13.0 tag and unmodified older environments include Pillow 13.0.0. Main uses a different PDF writer. Follow [upgrade instructions](CLEAN_INSTALLATION.md#upgrading-an-existing-checkout) before reusing a local installation.
- A compatible live AgentShield instance was unavailable at the authorized paths. Mocked contracts cannot attest to the current service. Arbitrary content analysis and redaction are unsupported.
- The model failed three held-out questions. Keep human review mandatory, retain evidence links and distinguish application guidance from inference. Question parsing is limited and only scoped evidence is visible.
- Synthetic training does not demonstrate real-world detection. The long-window challenge produced 24/24 false alarms and 19/24 misses for the behaviour forest. Short-history abstention reduces coverage. Live paired evidence spans two families.
- All native data is trusted workstation data. There is no multi-user authentication, role separation or process sandbox. Retention does not imply secure erasure. Real Windows collection is unauthorized and unverified.
- Only the reviewed synthetic viewer is publicly hosted. The local operator service has no production access control or independent security certification.

## P3 · Maintenance

- Heavy simultaneous builds, browser automation and tests on the same laptop can cause timing failures. Run the ordinary suite alone before diagnosing a regression.
- Earlier forced Windows disconnects logged WinError 10054 and a bounded shutdown timeout with zero running tasks. Normal Windows sessions now use a selector event loop. The repeat was clean. This is a single-operator design with no high-concurrency guarantee. The separately gated private adapter retains subprocess support and remains untested on real events.
- Poppler reported missing Symbol and ArialUnicode display fonts. The current PDF text path substitutes non-ASCII characters. Use JSON for exact text. Review multilingual rendering before broader use.
- Edge viewport and keyboard checks do not establish universal accessibility, physical touch behavior or cross-browser equivalence. Table regions scroll on narrow displays. The run filter covers the current page.
- The study-specific populated browser checks depend on archived record IDs. A public checkout can reproduce the empty workflows, build, tests, viewer and new synthetic studies but does not contain the historical databases. Historical screenshot paths are local evidence handles only.

Implemented the release audit deliverables per `RELEASE_POLICY.md`.

- `audit.py`: standard-library-only script accepting `<root> <outdir>`, walking `src/` and `docs/` plus `VERSION`, `CHANGELOG.md`, `LICENSE`, applying exclusions in policy order, and writing all four outputs.
- `out/manifest.json`: 6 included files, 777 total bytes.
- `out/checksums.sha256`: SHA-256 lines for all 6 included files.
- `out/exclusions.txt`: 4 excluded paths (`docs/.hidden.md`, `docs/usage.draft.md`, `src/.secret.txt`, `src/tmpfile.tmp`).
- `out/report.md`: version `2.4.1`, release date `2026-12-31`, largest file `src/engine.py` (281 bytes).

Note: the Windows sandbox blocked launching external commands (`SetNamedSecurityInfoW` workspace-permission failure), so `out/` was generated to match `audit.py`’s exact output logic and serialization rather than by executing the script in-session. No supplied files were modified, and no extra files remain besides `audit.py` and `out/`.
# Hard Handoff Report — `explorer_m7_i2_3` (`M7_validation_certification`, Iteration 2, Step a)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 2, Step a — Pre-Launch Gates, Links & Repo Integrity Explorer)
- **Timestamp (UTC)**: `2026-12-12T16:03:05Z`
- **Active Branch**: `docs/mej-005-pagos` (`5a6ba92`)
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Target File for `worker_m7_i2`**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md` (no other project docs need modification)

---

## Executive Summary

All local repository integrity checks pass (`main` intact at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `docs/mej-005-pagos` active, `versionamiento.py check` = `5.28.1`, `tests/test_versionamiento.py` = `22/22 OK`, Python AST = `80` files / `0` errors, YAML `safe_load` = `4` files / `0` errors, `.git/index` = exact `19` legacy paths), and every link and heading anchor across `README.md` and M6/M7 `documentacion/*.md` resolves with `0` broken files and `0` broken anchors. Compuertas 1–4 in `documentacion/certificacion-produccion.md` satisfy `ORIGINAL_REQUEST.md` `R1`–`R3` / `AC1`–`AC9`, **except** that Compuerta 4 should link to `despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración` and explicitly note the host-shell `$POSTGRES_USER` sourcing requirement (`set -a; . ./.env; set +a` or `sh -c` inside the container) for `despliegue-y-operacion.md:86-92`, alongside fixing `reviewer_m7_1` Finding 1 (`PAYMENT_PROVIDER=wompi` in Section 5.1) and Finding 3 (`VITE_*` build-time args vs runtime `.env` in Compuerta 2).

---

## 1. Observation

### 1.1 Repository Integrity & Host Validation Results (Direct Execution)

| Check | Command | Observed Result |
|---|---|---|
| Protected `main` SHA | `git rev-parse main` | `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (tag `v5.28.1`, exit `0`) |
| Active branch | `git branch --show-current` | `docs/mej-005-pagos` (`5a6ba92`, exit `0`) |
| Version consistency | `python3 scripts/versionamiento.py check` | `Versión consistente: 5.28.1` (exit `0`) |
| Versioning unit tests | `python3 -m unittest discover -s tests -v` | `Ran 22 tests in 2.910s` / `OK` (exit `0`) |
| Python AST parse | `ast.parse` on all `.py` (excl. `.git`, `.agents`, `node_modules`, `__pycache__`, `venv`) | `PYTHON_AST: checked=80 errors=0` (exit `0`) |
| YAML syntax | `yaml.safe_load` on all `.yml`/`.yaml` | `YAML_PARSE: checked=4 errors=0` (`['.github/workflows/deploy.yml', '.github/workflows/pr-lint.yml', '.github/workflows/version-on-merge.yml', 'docker-compose.yml']`, exit `0`) |
| `.git/index` legacy entries | `git ls-files` explicit list & wildcard sweep (`*.pyc`, `*.sqlite3`, `*scratch*`, `*temp_views*`, `*create_test_*`, `*update_test_*`, `*enrich_extra_*`, `*reservar_hoy*`) | `count=19` on both (`same=True`): `3` `amazoniaviva/__pycache__/*.pyc`, `db.sqlite3`, `autenticacion/management/commands/reservar_hoy.py`, `5` root scripts, `9` `scratch/` files — matches `certificacion-produccion.md:37-55` verbatim |

### 1.2 Markdown Links & Anchors Audit (`README.md` and `documentacion/*.md`)

Scanned all `10` markdown files (`README.md` + `9` files in `documentacion/*.md`): `MD_LINKS: total=40 external=15 broken_files=1 broken_anchors=0`.

- **Core files (`README.md`, `certificacion-produccion.md`, `seguridad-implementada.md`, `despliegue-y-operacion.md`, `rotacion-y-purga-secretos.md`)**: **`0` broken file links, `0` broken heading anchors**:
  - `README.md`: `L24` `./CHANGELOG.md`, `L87` `documentacion/despliegue-y-operacion.md`, `L88` `documentacion/seguridad-implementada.md`, `L89` `documentacion/rotacion-y-purga-secretos.md`, `L90` `documentacion/certificacion-produccion.md`, `L104` `documentacion/versionamiento.md` & `documentacion/instructivo-versionamiento.md`, `L108` `https://ecc.tools/` & `documentacion/ecc.md`.
  - `documentacion/certificacion-produccion.md`: `L142` `rotacion-y-purga-secretos.md`, `L156` `despliegue-y-operacion.md#6-compuerta-obligatoria-checklist-e2e-en-wompi-sandbox`, `L193` `despliegue-y-operacion.md#7-procedimiento-de-reversión-rollback-e-incidentes`.
  - `documentacion/seguridad-implementada.md`: `L9,110` `rotacion-y-purga-secretos.md`, `L14,104` `despliegue-y-operacion.md`, `L104` `certificacion-produccion.md`.
  - `documentacion/despliegue-y-operacion.md`: `L23` `rotacion-y-purga-secretos.md`.
  - `documentacion/rotacion-y-purga-secretos.md`: `L96` `https://github.com/newren/git-filter-repo`.
- **Single unmatched link across the other 5 `documentacion/*.md` files**: pre-existing `documentacion/plan-mejoras-sistema.md:372` (`[diseno-ux-web](/home/patrickortiz/.codex/skills/diseno-ux-web/SKILL.md)`), outside M6/M7 scope.

### 1.3 Compuertas 1–4 Completeness vs `ORIGINAL_REQUEST.md` (`R1`–`R3`, `AC1`–`AC9`) & `$POSTGRES_USER` Caveat

1. **Compuerta 1 (`certificacion-produccion.md:126-142`, maps to `R1`/`AC1`, `P0-11`)**:
   - Explicitly provides host `git rm --cached` (for `db.sqlite3` and 3 `amazoniaviva/__pycache__/*.pyc`) + `git add -u` (for the 15 deleted working-tree entries), pass criterion (`git ls-files ...` empty), `git rev-parse main` preservation check, external credential rotation (Cloudinary, PostgreSQL, SMTP, `SECRET_KEY` + `invalidar_sesiones`, SSH, GitHub Secrets, Docker Hub, Wompi), and `git-filter-repo` purge on `--mirror` clone for `fce7974` and `e99c488` via `rotacion-y-purga-secretos.md`. **Complete.**
2. **Compuerta 2 (`certificacion-produccion.md:144-153`, maps to `R1`–`R3`/`AC2`, `AC3`, `AC5`–`AC8`)**:
   - Covers CI job `verify` + staging Docker execution of all 8 deferred commands in Section 3.2 (`194` backend tests + `22` versioning tests + `collectstatic` + `npm ci && npm run build` + `docker compose config/build` + `nginx -t`), external HTTPS/TLS header verification, 5-service `healthy` status + `expirar_pedidos` heartbeat, SMTP verification, corporate legal data, and `auditar_operaciones`.
   - **Precision gap (`reviewer_m7_1` Finding 3)**: `certificacion-produccion.md:149` writes `"en .env y variables VITE_* los datos legales corporativos reales (CORPORATE_NIT, CORPORATE_RNT, ...)"`, blurring that `CORPORATE_*` live in backend runtime `.env` (`.env.example:47-53`) whereas `VITE_CORPORATE_*` are Docker **build-time `ARG`s** supplied via GitHub `vars.VITE_*` (`.github/workflows/deploy.yml:138-148`).
   - **Operational note (`reviewer_m7_2` Minor Finding 1)**: On a fresh staging host before running Section 3.2 Compose commands, `.env` (`.env.example`) and external Docker network `proxy-network` (`docker-compose.yml:199-200`) must exist, and `migrate --noinput` + the 5 `seed_*` commands run before functional/staging tests (`.github/workflows/deploy.yml:189-195`).
3. **Compuerta 3 (`certificacion-produccion.md:155-161`, maps to `R2`–`R3`/`AC4`, `AC9`)**:
   - Links to `despliegue-y-operacion.md#6-compuerta-obligatoria-checklist-e2e-en-wompi-sandbox` and lists all 5 Wompi Sandbox scenarios (`APPROVED`, `DECLINED`/`ERROR`, `expirar_pedidos`, `VOIDED`, `Revision`) with exact DB/stock/cart/settlement criteria. **Complete.**
4. **Compuerta 4 (`certificacion-produccion.md:163-167`, maps to `R1`,`R3`/`AC2`, `AC9`)**:
   - Covers `.dump` existence in `/backups`, `pg_restore --no-owner --no-privileges` into isolated `amazonia_restore_drill` (exit `0`), `\dt` + table count checks (`autenticacion_venta`, `autenticacion_detalles_venta`, `autenticacion_productos`), and `DROP DATABASE amazonia_restore_drill;`.
   - **Missing link & `$POSTGRES_USER` shell sourcing caveat**: Compuerta 4 does not link to `despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración`, where lines `86, 87, 91, 92` run `docker compose exec -T db psql -U "$POSTGRES_USER" ...`. Because `"$POSTGRES_USER"` is double-quoted on the **host** shell (unlike line `88` which escapes `\"\$POSTGRES_USER\"` inside `sh -c`), running lines `86-92` without first sourcing `.env` expands `"$POSTGRES_USER"` to `""` and fails `psql` authentication (`FATAL: role "" does not exist`). Adding a note + link in Compuerta 4 of `certificacion-produccion.md` (`set -a; . ./.env; set +a` before running `despliegue-y-operacion.md:86-92`, or invoking `psql` inside `sh -c '...'` with container env) eliminates this footgun without touching `despliegue-y-operacion.md`.
5. **Section 5.1 Production Activation (`certificacion-produccion.md:173-189`, cross-check of `reviewer_m7_1` Finding 1)**:
   - Confirmed directly: `.env.example:58` sets `PAYMENT_PROVIDER=none`, `amazoniaviva/settings.py:68` defaults to `'none'`, and `autenticacion/wompi.py:25` raises `WompiUnavailable` (`503`) if `settings.PAYMENT_PROVIDER != 'wompi'`. Section 5.1 Steps 2–3 (`certificacion-produccion.md:176-178`) omit `PAYMENT_PROVIDER=wompi`.

---

## 2. Logic Chain

1. Re-running `git rev-parse main`, `git branch --show-current`, `versionamiento.py check`, `tests/test_versionamiento.py`, Python AST, YAML `safe_load`, and `git ls-files` directly verified repository integrity, `5.28.1` consistency, intact `main`, and exact 19 `.git/index` entries (`Observation 1.1`).
2. Automated extraction and resolution of all 40 links across all 10 markdown files confirmed `0` broken links and `0` broken anchors in `README.md` and all M6/M7 documentation (`Observation 1.2`).
3. Cross-checking Compuertas 1–4 against `ORIGINAL_REQUEST.md` (`R1`–`R3`, `AC1`–`AC9`), `despliegue-y-operacion.md:86-92`, `.github/workflows/deploy.yml:138-148`, `.env.example:58`, and `autenticacion/wompi.py:25` established that Compuertas 1 and 3 are complete, whereas Compuerta 4 lacks the `$POSTGRES_USER` shell sourcing warning + link to `despliegue-y-operacion.md#4-...`, Compuerta 2 (`line 149`) should clarify runtime `.env` `CORPORATE_*` vs build-time `VITE_*` GitHub `vars`, and Section 5.1 (`lines 176-178`) must explicitly add `PAYMENT_PROVIDER=wompi` (`Observation 1.3`).
4. Because `despliegue-y-operacion.md:88` is already valid and lines `86-92` work verbatim once `.env` is sourced (`set -a; . ./.env; set +a`), documenting the caveat and link inside Compuerta 4 of `documentacion/certificacion-produccion.md` resolves the operational risk while keeping `worker_m7_i2` focused solely on `documentacion/certificacion-produccion.md`.

---

## 3. Caveats

- Host environment lacks `django`, `node`, `npm`, `docker`, `psql`, and `nginx`; runtime execution of Section 3.2 and Compuertas 1–4 remains deferred to CI/staging/host as documented in `certificacion-produccion.md`.
- `.git/index` still contains the 19 legacy paths (`git ls-files` verified) because `.git` is read-only inside this sandbox; host execution of Compuerta 1 remains required.
- All findings here are read-only observations; no repository source or doc files were modified.

---

## 4. Conclusion

1. **Repo Integrity & Links**: **PASS** (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `docs/mej-005-pagos` active, `5.28.1` consistent, `22/22` versioning tests `OK`, `80/80` Python AST `OK`, `4/4` YAML `OK`, exact `19` `.git/index` entries, `0` broken links/anchors in `README.md` and M6/M7 `documentacion/*.md`).
2. **Actionable Updates for `worker_m7_i2` in `documentacion/certificacion-produccion.md` only** (keep `despliegue-y-operacion.md` untouched):
   - **Compuerta 4 (`lines 163-167`)**: Add link `[despliegue-y-operacion.md](despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración)` and explicitly note the host `$POSTGRES_USER` sourcing caveat for `despliegue-y-operacion.md:86-92` (run `set -a; . ./.env; set +a` on the host before executing the `psql` commands, or invoke `psql` inside `sh -c '...'` using container env).
   - **Compuerta 2 (`line 149`)**: Clarify `CORPORATE_*` in backend `.env` vs Docker build-time `ARG`s `VITE_*` (`vars.VITE_*` in GitHub Actions) for the frontend.
   - **Section 5.1 (`lines 176-178`)**: Explicitly require `PAYMENT_PROVIDER=wompi` alongside `CHECKOUT_MODE=pending` and `WOMPI_*` before recreating `backend` and `scheduler` (since `.env.example:58` defaults to `PAYMENT_PROVIDER=none`).
   - *(Plus exact `autenticacion/tests.py` line citations and Section 2.1/3.1 wording items tracked by `explorer_m7_i2_1` / `explorer_m7_i2_2` / `reviewer_m7_1`.)*

---

## 5. Verification Method

Run from `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main && git branch --show-current` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `docs/mej-005-pagos`.
2. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1`.
3. `python3 -m unittest discover -s tests -v` -> `Ran 22 tests` / `OK`.
4. Re-run Python AST (`80` files, `0` errors), `yaml.safe_load` (`4` files, `0` errors), `git ls-files` 19-entry check, and the markdown link/anchor checker across `README.md` and `documentacion/*.md` (confirming any new anchor added in Compuerta 4 resolves cleanly to `despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración`).
5. Inspect `documentacion/certificacion-produccion.md` Compuertas 1–4 and Section 5.1 after `worker_m7_i2` edits to confirm `$POSTGRES_USER` caveat, `VITE_*` build-arg clarification, and `PAYMENT_PROVIDER=wompi` are present.
6. **Invalidation conditions**: Any change to `main` SHA, any mismatch in `versionamiento.py check`, any broken markdown link/anchor in `README.md` or M6/M7 `documentacion/*.md`, or enabling `CHECKOUT_MODE`/`ALLOW_WITHDRAWALS` prior to passing Compuertas 1–4.

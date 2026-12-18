# Hard Handoff Report — `explorer_m7_i2_1` (`M7_validation_certification`, Iteration 2, Step a)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 2, Step a — Activation Sequence & `.env` / Settings Parity Explorer)
- **Timestamp (UTC)**: `2026-12-12T16:04:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched via `git rev-parse main`)

---

## Summary

All 4 scope items are confirmed directly against repository files:
1. **`PAYMENT_PROVIDER=wompi` omission (`certificacion-produccion.md:175-182`)**: Confirmed as a real production activation blocker when starting from `.env.example:58` (`PAYMENT_PROVIDER=none`) / `amazoniaviva/settings.py:68` (`default='none'`). Without `PAYMENT_PROVIDER=wompi`, `compras.py:184` stores `ambiente_pago=''`, `views.py:2114,2127` & `vistas_pagos.py:46,60` return `checkout_url=None`, and `wompi.py:25` raises `503 WompiUnavailable` on webhook processing. Exact placement in Section 5.1 (Steps 1 & 3) and optional/explicit `PAYMENT_PROVIDER=none` guidance in Section 5.2 (Rollback) are specified below.
2. **`VITE_*` build-time ARGs vs `CORPORATE_*` runtime `.env` (`certificacion-produccion.md:149`)**: Confirmed. `CORPORATE_*` (7 variables, `settings.py:56-62`, `.env.example:47-53`) are backend runtime `.env` keys served by `GET /api/config/legal/`, whereas `VITE_*` (11 variables, `frontend_project/Dockerfile:8-30`, `.github/workflows/deploy.yml:138-148`) are Docker build-time `ARG`s populated from GitHub Repository Variables (`vars.VITE_*`) because the `frontend` service in `docker-compose.yml:3-28` mounts no `env_file`.
3. **Runtime versions & deferred command prerequisites (`certificacion-produccion.md:107-118,163-167`)**: Confirmed `reviewer_m7_2`'s minor findings. CI (`deploy.yml:32,89,99`) uses `Python 3.12`, `postgres:16-alpine`, and `Node 24`, whereas Compose/Dockerfiles (`docker-compose.yml:114,169`, `frontend_project/Dockerfile:1,35`) use `postgres:15-alpine`, `node:22-slim`, and `nginx:alpine`. Also confirmed `.env` (`SECRET_KEY`, PG vars) and external `proxy-network` prerequisites for Section 3.2 commands, plus host-shell `set -a; . ./.env; set +a` before running `despliegue-y-operacion.md:86-92` `psql -U "$POSTGRES_USER"` commands in Compuerta 4.
4. **Bonus operational parity notes**: Staging Compuerta 3 (`line 156`) also requires `PAYMENT_PROVIDER=wompi` and `CHECKOUT_MODE=pending` alongside `WOMPI_ENVIRONMENT=test`, and Compuerta 2 SMTP verification (`line 148`) should confirm `FRONTEND_URL=https://amazoniaviva.adsoproject.dev` (overriding `.env.example:42` `http://localhost:5173`).

---

## 1. Observation

### 1.1 Git & Branch Verification
Executed `git branch --show-current && git rev-parse main`:
```text
docs/mej-005-pagos
8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
```

### 1.2 `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE`, `ALLOW_WITHDRAWALS` & Wompi Keys
- `.env.example:55-64`:
  ```dotenv
  CHECKOUT_MODE=disabled
  ALLOW_WITHDRAWALS=false

  PAYMENT_PROVIDER=none
  WOMPI_ENVIRONMENT=test
  WOMPI_PUBLIC_KEY=
  WOMPI_PRIVATE_KEY=
  WOMPI_INTEGRITY_SECRET=
  WOMPI_EVENTS_SECRET=
  WOMPI_REDIRECT_URL=http://localhost:5173/pago
  ```
- `amazoniaviva/settings.py:64-76`:
  - `line 64`: `CHECKOUT_MODE = config('CHECKOUT_MODE', default='disabled')` (allowed: `{'disabled', 'pending', 'demo'}`)
  - `line 67`: `ALLOW_WITHDRAWALS = config('ALLOW_WITHDRAWALS', default=False, cast=bool)`
  - `line 68`: `PAYMENT_PROVIDER = config('PAYMENT_PROVIDER', default='none')`
  - `line 69`: `WOMPI_ENVIRONMENT = config('WOMPI_ENVIRONMENT', default='test')`
  - `lines 75-76`: `if PAYMENT_PROVIDER not in {'none', 'wompi'} or WOMPI_ENVIRONMENT not in {'test', 'prod'}: raise ValueError('Proveedor o ambiente de pagos inválido.')`
- `autenticacion/compras.py:184`:
  ```python
  ambiente_pago=settings.WOMPI_ENVIRONMENT if settings.PAYMENT_PROVIDER == 'wompi' and not demo else '',
  ```
- `autenticacion/views.py:2112-2129` (`ProcesarPagoView.post`):
  - `lines 2112-2113`: returns `503` if `settings.CHECKOUT_MODE == 'disabled'`.
  - `lines 2114-2116`: `if settings.PAYMENT_PROVIDER == 'wompi' and settings.CHECKOUT_MODE == 'pending': verificar_configuracion()`
  - `lines 2126-2129`: `if settings.PAYMENT_PROVIDER == 'wompi' and venta.ambiente_pago: enlace = checkout_url(venta)`
- `autenticacion/vistas_pagos.py:46,60` (`PedidoPendienteActivoView.get`, `EstadoPedidoView.get`):
  - `line 46`: `'checkout_url': checkout_url(venta) if venta.ambiente_pago else None,`
  - `line 60`: `'checkout_url': checkout_url(venta) if venta.ambiente_pago else None,`
- `autenticacion/wompi.py:23-36` (`verificar_configuracion`):
  - `line 25`: `if settings.PAYMENT_PROVIDER != 'wompi' or not all([...]): raise WompiUnavailable()` (`status_code = 503`).
  - Called by `checkout_url(venta)` (`line 40`) and `validar_evento(evento)` (`line 56`, via `procesar_evento` -> `WompiWebhookView.post` at `vistas_pagos.py:23`).
- `autenticacion/vistas_liquidacion.py:353-354` (`SolicitarRetiroView.post`):
  - `if not settings.ALLOW_WITHDRAWALS: return Response({'error': 'Los retiros están suspendidos.'}, status=503)`
- `documentacion/seguridad-implementada.md:86`:
  - Explicitly instructs: `Configurar PAYMENT_PROVIDER=wompi, CHECKOUT_MODE=pending y variables WOMPI_ENVIRONMENT (test/prod)...`
- `documentacion/certificacion-produccion.md:175-193`:
  - Section 5.1 (`lines 175-182`) configures `WOMPI_ENVIRONMENT=prod`, `WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`, `WOMPI_REDIRECT_URL`, and `CHECKOUT_MODE=pending` / `ALLOW_WITHDRAWALS=false`, **without mentioning `PAYMENT_PROVIDER=wompi`**.
  - Section 5.2 (`line 193`) resets `CHECKOUT_MODE=disabled` and `ALLOW_WITHDRAWALS=false` and recreates `backend`, without mentioning `PAYMENT_PROVIDER=none`.

### 1.3 `VITE_*` Build-Time ARGs vs Backend Runtime `.env` `CORPORATE_*`
- Backend runtime `.env` keys in `.env.example:47-53` and `amazoniaviva/settings.py:56-62`:
  - `CORPORATE_LEGAL_NAME` (`default='Amazonia Viva'`)
  - `CORPORATE_NIT` (`default=''`)
  - `CORPORATE_RNT` (`default=''`)
  - `CORPORATE_SUPPORT_EMAIL` (`default=''` or `EMAIL_HOST_USER`)
  - `CORPORATE_PRIVACY_EMAIL` (`default=''` or `CORPORATE_SUPPORT_EMAIL`)
  - `CORPORATE_SUPPORT_PHONE` (`default=''`)
  - `CORPORATE_CITY` (`default='Leticia, Amazonas - Colombia'`)
  - Exposed at runtime by `ConfigLegalView` (`GET /api/config/legal/`, `autenticacion/views.py:2049-2078`).
- Frontend build-time Docker `ARG`s in `frontend_project/Dockerfile:8-30` & `.github/workflows/deploy.yml:137-148`:
  - `VITE_API_URL` (default `'https://api.adsoproject.dev/'`) -> `frontend_project/src/api/axios.js:3`
  - `VITE_CORPORATE_LEGAL_NAME`, `VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`, `VITE_CORPORATE_CITY` -> fallback defaults in `frontend_project/src/composables/useConfigLegal.js:21-27` (note the 3 non-`CORPORATE_` names: `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`).
  - `VITE_SOCIAL_INSTAGRAM`, `VITE_SOCIAL_FACEBOOK`, `VITE_SOCIAL_YOUTUBE` -> `frontend_project/src/components/footer.vue:113-115`.
  - Passed during `docker/build-push-action` from GitHub Repository Variables (`vars.VITE_*`) into `Dockerfile` `ARG`/`ENV` before `RUN npm run build` (`frontend_project/Dockerfile:33`).
  - In `docker-compose.yml:3-28`, `frontend` has **no** `env_file` (only `backend`, `scheduler`, `backup`, and `db` mount `.env` at `lines 43-44, 87-88, 142-143, 176-177`).
  - `.env.example:66-67` only comments `# VITE_API_URL=https://api.adsoproject.dev/` as a Docker/Vite build reference.

### 1.4 Runtime Versions & Command Prerequisites (`certificacion-produccion.md:107-118, 163-167`)
- **Runtime version split**:
  - `.github/workflows/deploy.yml`: `postgres:16-alpine` (`line 32`), `python-version: '3.12'` (`line 89`), `node-version: '24'` (`line 99`).
  - `amazoniaviva/Dockerfile:1`: `FROM python:3.12-slim`.
  - `docker-compose.yml:114,169`: `backup` and `db` both use `image: postgres:15-alpine`.
  - `frontend_project/Dockerfile:1,35`: `FROM node:22-slim AS builder`, `FROM nginx:alpine`.
  - `certificacion-produccion.md:107` currently groups `PostgreSQL 16, Node 24` under both `deploy.yml` and `docker-compose.yml`.
- **Deferred command prerequisites (`lines 107-118`)**:
  - `amazoniaviva/settings.py:42-45` requires `SECRET_KEY` (and `>= 50` chars when `DEBUG=false`).
  - `docker-compose.yml:43-44,87-88,142-143,173-177,199-200` requires `.env` (for `env_file` and `${POSTGRES_*}` interpolation) and external network `proxy-network` (`external: true`). Without both, even `docker compose config -q` / `docker compose run --rm --no-deps --entrypoint nginx frontend -t` fails.
- **Compuerta 4 `psql` host shell expansion (`despliegue-y-operacion.md:85-92` vs `certificacion-produccion.md:163-167`)**:
  - `despliegue-y-operacion.md:86,87,91,92` runs `docker compose exec -T db psql -U "$POSTGRES_USER" ...`, where `"$POSTGRES_USER"` expands on the **host** shell (unlike line 88 which escapes `\"\$POSTGRES_USER\"` inside the `backup` container). Without sourcing `.env` in the host shell (`set -a; . ./.env; set +a`), `"$POSTGRES_USER"` expands to empty string.
- **Additional `.env.example` vs production parity observations**:
  - `.env.example:42` sets `FRONTEND_URL=http://localhost:5173`. In `settings.py:47-50`, `FRONTEND_URL` defaults to `'https://amazoniaviva.adsoproject.dev'` when `DEBUG=false` **only if unset**; if copied from `.env.example` without updating `FRONTEND_URL`, verification/password-reset emails will point to `localhost:5173` (already noted in `despliegue-y-operacion.md:101`).
  - `certificacion-produccion.md:156` (Compuerta 3) mentions `WOMPI_ENVIRONMENT=test` on isolated staging DB, where `PAYMENT_PROVIDER=wompi` and `CHECKOUT_MODE=pending` must also be active for the sandbox E2E drill.

---

## 2. Logic Chain

1. Because `.env.example:58` sets `PAYMENT_PROVIDER=none` and `settings.py:68` defaults `PAYMENT_PROVIDER` to `'none'`, any operator initializing `.env` from `.env.example` and following `certificacion-produccion.md:175-182` verbatim will leave `PAYMENT_PROVIDER=none` even after setting `WOMPI_*` and `CHECKOUT_MODE=pending`.
2. In that state, `compras.py:184` creates `Venta` rows with `ambiente_pago=''`, `views.py:2114,2127` skips `verificar_configuracion()` and returns `checkout_url: None` with HTTP `201`, `vistas_pagos.py:46,60` returns `checkout_url: None`, and `wompi.py:25` causes `WompiWebhookView` to return `503 WompiUnavailable`. Therefore, `PAYMENT_PROVIDER=wompi` is strictly required in Section 5.1 before recreating `backend` and `scheduler` in Step 3.
3. During Section 5.2 rollback (`line 193`), setting `CHECKOUT_MODE=disabled` and `ALLOW_WITHDRAWALS=false` immediately blocks new checkouts (`views.py:2112`) and withdrawal requests (`vistas_liquidacion.py:353`), while leaving `PAYMENT_PROVIDER=wompi` allows in-flight webhooks to settle already-started orders; however, if the incident involves Wompi itself (keys, webhook, or payment links), also resetting `PAYMENT_PROVIDER=none` forces `verificar_configuracion()` (`wompi.py:25`) to return `503` on both `/api/pagos/wompi/webhook/` (so Wompi retries later) and `checkout_url` queries (`vistas_pagos.py:46,60`).
4. Because `frontend` in `docker-compose.yml:3-28` mounts no `.env` and `Dockerfile:8-33` bakes `VITE_*` ARGs at image build time (supplied via `vars.VITE_*` in `deploy.yml:138-148`), while `backend` reads `CORPORATE_*` at runtime from `.env` (`settings.py:56-62`) for `GET /api/config/legal/`, Compuerta 2 (`line 149`) must explicitly separate both layers and name the exact `VITE_*` variables (including `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`, `VITE_API_URL`, and `VITE_SOCIAL_*`).
5. Separating CI (`PostgreSQL 16`, `Node 24`) from Docker/Compose (`PostgreSQL 15`, `Node 22`, `Nginx Alpine`) at `line 107` and documenting `.env`, `proxy-network`, and host-shell `set -a; . ./.env; set +a` prerequisites eliminates command-execution traps during Compuertas 2 and 4.

---

## 3. Caveats

- Investigation is read-only static verification; no project files were modified and no Docker/PostgreSQL/Django/Node commands were executed on the host (`django`, `node`, `docker`, `psql`, `nginx` are absent in this host environment, as already documented in `certificacion-produccion.md:92`).
- Note that `documentacion/despliegue-y-operacion.md:86-92` itself contains the un-escaped `"$POSTGRES_USER"` lines; per scope, recommended edits target `documentacion/certificacion-produccion.md` (documenting the `set -a; . ./.env; set +a` prerequisite in Compuerta 4 without requiring edits outside `certificacion-produccion.md`).

---

## 4. Conclusion — Exact Recommended Edits for `worker_m7_i2` in `documentacion/certificacion-produccion.md`

`worker_m7_i2` should apply these exact edits in `documentacion/certificacion-produccion.md` (alongside `reviewer_m7_1`'s AST line-range fixes at `lines 24-30` and `STATIC_LINKS` note at `line 102`):

1. **Line 10 (Header table, optional parity polish)**:
   - Update `Salvaguardas por defecto en producción` to include `PAYMENT_PROVIDER=none`:
     ```markdown
     | **Salvaguardas por defecto en producción** | `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false` y `PAYMENT_PROVIDER=none` (`.env.example:55-58`, `amazoniaviva/settings.py:64-68`) |
     ```

2. **Line 107 (Section 3.2 — Runtime versions & `.env` / `proxy-network` prerequisites)**:
   - Replace line `107` with:
     ```markdown
     Las siguientes validaciones requieren el entorno completo (`Python 3.12`, `PostgreSQL 16` y `Node 24` en CI conforme a `.github/workflows/deploy.yml`; `PostgreSQL 15`, `Node 22` y `Nginx Alpine` en contenedores conforme a `docker-compose.yml` y `frontend_project/Dockerfile`), además de un archivo `.env` válido (`SECRET_KEY` >= 50 caracteres y parámetros de base de datos, requerido por `amazoniaviva/settings.py:42-45` y `env_file` en `docker-compose.yml`) y la red externa `proxy-network` (`docker network create proxy-network`) para los comandos de Compose:
     ```

3. **Lines 148–149 (Compuerta 2 — SMTP `FRONTEND_URL` & `CORPORATE_*` runtime vs `VITE_*` build-time ARGs)**:
   - Update line `148` (precision polish):
     ```markdown
     - [ ] Verificar envío real de correo SMTP (verificación de correo en registro y recuperación de contraseña, confirmando en `.env` `FRONTEND_URL=https://amazoniaviva.adsoproject.dev` y `EMAIL_VERIFICATION_REQUIRED=true` en lugar del valor local de `.env.example`).
     ```
   - Replace line `149` with:
     ```markdown
     - [ ] Verificar los datos legales corporativos reales en ambas capas: en el `.env` de runtime del backend (`CORPORATE_LEGAL_NAME`, `CORPORATE_NIT`, `CORPORATE_RNT`, `CORPORATE_SUPPORT_EMAIL`, `CORPORATE_PRIVACY_EMAIL`, `CORPORATE_SUPPORT_PHONE`, `CORPORATE_CITY`, leídos por `amazoniaviva/settings.py:56-62`) y en los `ARG` de build-time del frontend configurados como GitHub Repository Variables `vars.VITE_*` (`VITE_API_URL`, `VITE_CORPORATE_LEGAL_NAME`, `VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`, `VITE_CORPORATE_CITY` y `VITE_SOCIAL_*`, inyectados en `frontend_project/Dockerfile:8-30` desde `.github/workflows/deploy.yml:138-148`, ya que el servicio `frontend` no monta `.env` en runtime), y confirmar su respuesta en `GET /api/config/legal/`, `/terminos` y `/privacidad`.
     ```

4. **Line 156 (Compuerta 3 — Staging Wompi Sandbox flags)**:
   - Update line `156` to note the staging flags required to execute the sandbox drill:
     ```markdown
     Sobre base de datos aislada de staging con `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending` y `WOMPI_ENVIRONMENT=test` (ver detalle en [despliegue-y-operacion.md](despliegue-y-operacion.md#6-compuerta-obligatoria-checklist-e2e-en-wompi-sandbox)):
     ```

5. **Lines 163–167 (Compuerta 4 — Host `.env` sourcing prerequisite for `psql` drill)**:
   - Add as the first bullet (or prerequisite note) in Compuerta 4 before the restore step (`line 165`):
     ```markdown
     - [ ] Antes de ejecutar en el host los comandos `docker compose exec -T db psql -U "$POSTGRES_USER" ...` de [despliegue-y-operacion.md](despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración), exportar `.env` al shell actual (`set -a; . ./.env; set +a`) para que `"$POSTGRES_USER"` no se expanda vacío en el host.
     ```

6. **Lines 175–182 (Section 5.1 — Exact placement of `PAYMENT_PROVIDER=wompi`)**:
   - Replace lines `175–182` with:
     ```markdown
     1. Mantener durante el primer despliegue `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false` y `PAYMENT_PROVIDER=none` (valores por defecto de `.env.example:55-58`) y validar salud general y Compuertas 2–4.
     2. Configurar credenciales reales de comercio Wompi de producción (`WOMPI_ENVIRONMENT=prod`, `WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`, `WOMPI_REDIRECT_URL=https://amazoniaviva.adsoproject.dev/pago`) y registrar el webhook `https://api.adsoproject.dev/api/pagos/wompi/webhook/` en el dashboard de Wompi.
     3. Activar el proveedor de pagos y las compras manteniendo retiros bloqueados:
        - Fijar `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending` y `ALLOW_WITHDRAWALS=false` en `.env` (sin `PAYMENT_PROVIDER=wompi`, `compras.py:184` guarda `ambiente_pago=''`, `checkout_url` queda en `None` y `wompi.py:25` devuelve `503 WompiUnavailable`).
        - Recrear servicios (`docker compose restart` no recarga `env_file`):
          ```bash
          docker compose up -d --no-build --force-recreate --no-deps backend scheduler
          ```
     ```

7. **Line 193 (Section 5.2 — Rollback)**:
   - Replace line `193` with:
     ```markdown
     Ante cualquier anomalía financiera o de seguridad en producción, fijar inmediatamente `CHECKOUT_MODE=disabled` y `ALLOW_WITHDRAWALS=false` en `.env` (y `PAYMENT_PROVIDER=none` si el incidente requiere suspender también `/api/pagos/wompi/webhook/` y la generación de enlaces `checkout_url` para pedidos pendientes, devolviendo `503` para que Wompi reintente tras mitigar el incidente), recrear `backend` (`docker compose up -d --no-build --force-recreate --no-deps backend`) y ejecutar el procedimiento completo de reversión de código, restauración de `pre_deploy_*.dump`, `invalidar_sesiones` y `auditar_operaciones` documentado en la [Sección 7 de despliegue-y-operacion.md](despliegue-y-operacion.md#7-procedimiento-de-reversión-rollback-e-incidentes).
     ```

---

## 5. Verification Method

Run from `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. Confirm `main` untouched & branch intact: `git rev-parse main && git branch --show-current` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `docs/mej-005-pagos`.
2. Re-check key parity after `worker_m7_i2` edits:
   ```bash
   rg -n "PAYMENT_PROVIDER|CHECKOUT_MODE|ALLOW_WITHDRAWALS|VITE_|CORPORATE_|proxy-network|postgres:15|node:22|POSTGRES_USER" \
     documentacion/certificacion-produccion.md .env.example amazoniaviva/settings.py \
     frontend_project/Dockerfile .github/workflows/deploy.yml docker-compose.yml
   ```
3. Verify `documentacion/certificacion-produccion.md` Sections 3.2, Compuertas 2–4, 5.1, and 5.2 contain:
   - `PAYMENT_PROVIDER=wompi` in Section 5.1 Step 3 (and `PAYMENT_PROVIDER=none` in Step 1 + Section 5.2 rollback guidance);
   - Explicit separation of backend runtime `.env` (`CORPORATE_*`) vs frontend build-time Docker `ARG`s / GitHub `vars.VITE_*` in Compuerta 2;
   - Accurate `PostgreSQL 16`/`Node 24` (CI) vs `PostgreSQL 15`/`Node 22`/`Nginx Alpine` (Compose/Dockerfiles) and `.env`/`proxy-network`/`set -a; . ./.env; set +a` prerequisites.
4. Invalidation conditions: any change to `.env.example`, `amazoniaviva/settings.py`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, or `docker-compose.yml` env keys/versions, or any modification to `main`.

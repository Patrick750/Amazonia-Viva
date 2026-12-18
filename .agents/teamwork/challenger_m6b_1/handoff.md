# Hard Handoff — `challenger_m6b_1` (`M6b_p1_frontend`, Wave 3 Step d)

## Verdict: **CONFIRM**

**Overall Risk Assessment**: **LOW** (with `npm ci && npm run build` deferred to a Node-equipped host / CI runner during `M7_validation_certification`, as `node` and `npm` are not installed on this host).

---

## 1. Observation

All checks below were independently executed directly against the workspace files in `/home/patrick/Documentos/Proyectos/Amazonia-Viva` without modifying any project source file or git ref.

### 1.1 Environment, Git Baseline & Repository Tests
- `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
- `git branch --show-current` → `docs/mej-005-pagos`.
- `which node npm python3` → `no node`, `no npm`, `/usr/bin/python3` (exit `2` due to missing `node`/`npm`).
- `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`).
- `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 3.087s` → `OK` (exit `0`).
- `git status --porcelain frontend_project/` confirmed `M6b` source changes are confined to `frontend_project/index.html` and `frontend_project/src/**` (alongside pre-existing `M6a` files `frontend_project/Dockerfile` and `frontend_project/nginx.conf`).

### 1.2 Open-Redirect & Router Security (Direct File Inspection + 26-Payload Adversarial Harness)
- `frontend_project/src/utils/safeRedirect.js:1-31` exports `obtenerRedirectSeguro(rawRedirect, fallback = '/')`:
  - Normalizes arrays (`rawRedirect[0]`), rejects non-strings and empty/whitespace strings (`L2-6`).
  - Blocks control characters and backslashes (`/[\x00-\x1f\x7f\\]/`) and encoded slash/backslash prefixes (`/^\/(%2f|%5c)/i`) (`L9-11`).
  - Enforces single leading `/` (`!trimmed.startsWith('/') || trimmed.startsWith('//')`) (`L14-16`).
  - Parses via `new URL(trimmed, window.location.origin)`, checks `parsed.origin === window.location.origin`, re-checks `destino` starts with `/` and not `//` (mitigating dot-segment normalization such as `/.//.com`), and rejects `/auth/` loops (`destino.startsWith('/auth/')`) (`L19-26`).
- Python adversarial payload harness mirroring `safeRedirect.js` (26 test cases) confirmed:
  - `https://evil.com`, `http://evil.com/login`, `//evil.com`, `/\evil.com`, `/%2fevil.com`, `/%2Fevil.com`, `/%5cevil.com`, `/%5Cevil.com`, `/panel\nhttps://evil.com`, `\n//evil.com`, `javascript:alert(1)`, `data:text/html,<script>alert(1)</script>`, `['https://evil.com']`, `/auth/login`, `/auth/login?next=/panel`, `/auth/signup`, `/.//.com`, `'   '`, `None`, `123`, `{}` → all return `'/'`.
  - `['/panel/reservas']` → `'/panel/reservas'`; `/panel/reservas?tab=1` → `'/panel/reservas?tab=1'`; `/panel/reservas?tab=1#sec` → `'/panel/reservas?tab=1#sec'`.
  - Edge case observed: `/Auth/login` returns `'/Auth/login'` (case-sensitive `startsWith('/auth/')` at `safeRedirect.js:24` and `router/index.js:272`), which remains strictly same-origin (non-open-redirect, non-blocking minor edge case already noted by `reviewer_m6b_1`).
- `frontend_project/src/router/index.js`:
  - `meta.roles` verified exact on all 7 required routes: `/panel/dashboard` (`['agencia', 'proveedor']`, `L76`), `/panel/gestion-paquetes` (`['agencia']`, `L82`), `/panel/recorridos` (`['agencia']`, `L88`), `/panel/mi-recorrido` (`['turista']`, `L94`), `/mis-favoritos` (`['turista', 'agencia']`, `L135`), `/panel/compras` (`['agencia']`, `L206`), `/panel/mis-productos` (`['turista']`, `L212`).
  - Catch-all `/:pathMatch(.*)*` (`name: 'not_found'`, `L227-230`) included in `isPublic` (`L258`).
  - Unauthenticated protected navigation preserves `query: { redirect: to.fullPath }` (`L263-266`); authenticated `/auth/login` redirects via `obtenerRedirectSeguro(to.query.redirect, '/')` (`L272-277`).
- `frontend_project/src/App.vue:9`: `esRutaAutenticacion = computed(() => route.path.startsWith('/auth/') && route.name !== 'not_found')`.
- `frontend_project/src/views/NotFound.vue:15-55`: uses `<section>` root (no nested `<main>` inside `App.vue:16`) and `type="button"` on `Volver atrás`.
- `frontend_project/src/api/axios.js:43-47`, `frontend_project/src/views/login.vue:92-93`, `frontend_project/src/views/detalle-paquete.vue:239`, `frontend_project/src/views/detalle-producto.vue:57`: all preserve `?redirect=` and `login.vue` validates via `obtenerRedirectSeguro`.
- `frontend_project/src/views/pago.vue:41-42, 377-382`: `esUrlWompiSegura` verified against 6 adversarial Wompi URL payloads (`checkout.wompi.co.evil.com`, `http://`, `javascript:...`, `user@evil.com`, `//`) — all blocked.

### 1.3 Broken Links & Forbidden Patterns (Exhaustive 67 `.vue` + 25 `.js` Scan)
- Exhaustive scan of all `<router-link>`, `:to`, `router.push`, `router.replace`, `href`, `:href`, and `window.location` targets across all 67 `.vue` and 25 `.js` files in `frontend_project/src/`:
  - `Broken internal links: []` (0 unresolved internal routes; `dashboard.vue` `kpi.link` values `/panel/gestion-reservas`, `navigation.js` routes, `VentasProveedor.vue` `NAV_ITEMS`, `home.vue` `/auth/signup`, `feedback-experiencia.vue` `/panel/reservas`, `header.vue` `/mi-perfil` & `/perfil` all match `router/index.js`).
  - `Forbidden pattern hits: []` — zero occurrences of `/configuraciones`, `/auth/register`, `/panel/perfil-empresa`, `proximo_estado`, `horas_para_proximo`, `formatHours`, `mp-eta`, `eta-time`, `120+`, `4,800+`, `montoParsed`, `Confirmación instantánea`, or raw `:href="perfil.informacion_contacto.`.
  - `/mis-reservas` appears only as `router/index.js:16` component import alias and `views/mis-reservas.vue:99,140` backend API paths (`api/mis-reservas/`).
  - `"en tiempo real"` appears only in JS comments (`formulario.vue:146`, `header.vue:18`, `perfil-empresa.vue:406`, `perfil-turista.vue:223`) and real GPS map copy (`mis-reservas.vue:432`).

### 1.4 A11y & HTML/SFC Integrity (Full Python `HTMLParser` + Import Resolver)
- `frontend_project/index.html:2`: `<html lang="es">`.
- Across all 67 `.vue` and 25 `.js` files in `frontend_project/src/`:
  - `Import errors: []` (all `@/` and relative imports resolve to real files on disk).
  - `SFC block balance errors: []` (`<template>`, `<script>`, `<style>` blocks balanced).
  - `HTML template balance errors: []` (Python `HTMLParser` tag stack balanced across all 67 `.vue` files).
  - `Nested <button> in <label>: []`.
  - `Dialogs missing aria-modal='true': []`.
  - `External target='_blank' anchors missing rel='noopener noreferrer'`: 0 in any active application file (only unused Vite starter templates `HelloWorld.vue` and `TheWelcome.vue` have `rel="noopener"`).
  - Typeless `<button>` inside `<form>`: 0 real occurrences (`formulario.vue:1538,1572` both have explicit `type="button"` after `>` in `v-if`).

### 1.5 M3–M5 Carry-Forwards Parity (Frontend vs `autenticacion/models.py` & `schemas.py`)
- `pago.vue:676,686,719,729` `maxlength` (`150/30/255/120`) matches `autenticacion/models.py:519-522` (`envio_nombre=150`, `envio_telefono=30`, `envio_direccion=255`, `envio_apto=120`) and `autenticacion/schemas.py:13-16` (`nombre=150`, `telefono=30`, `direccion=255`, `apto=120`).
- `liquidacion.vue`: `montoParsed` removed (`0` matches).
- `detalle-paquete.vue:258-265`: `cargandoCupos` and `errorCupos` guards verified hoisted outside `if (esFlexible.value)`.
- `useCarrito.js:205-229` & `carrito.vue:43-70`: `actualizarFecha` is `async`, rolls back `item.fecha_reserva = anterior` on error returning `{ ok, error, fechaActual }`, and `manejarCambioFecha` syncs `cuposStatus` using `sync?.fechaActual || nuevaFecha`.
- `signup.vue:295-321,439,457-495`: `#tourist-phone` has `maxlength="20"` and inline `#tourist-phone-error` (`MensajeErrorTelefono`), organization inputs have `maxlength="50"` (matching `Agencia.nombre_agencia=50`, `Proveedor.nombre_empresa=50`, `numero_telefonico=20` in `autenticacion/models.py:47,50,70,79,94`), and `registrarCuenta` extracts `data?.nombre_agencia?.[0]` and `data?.nombre_empresa?.[0]`.

---

## 2. Logic Chain

1. **Adversarial Redirect & Auth Boundary**: Because `safeRedirect.js` executes strict character-class rejection, single-slash validation, post-`URL` origin + double-slash normalization checks, and `/auth/` loop rejection before `login.vue` calls `window.location.assign(destino)`, all 20+ external/encoded/protocol-relative/control-char/loop payloads fall back safely to `'/'`, while valid internal paths with query/hash are preserved.
2. **Route & Link Consistency**: Every static `<router-link>`, dynamic `:to`, `router.push`/`replace`, `href`, and `navigation.js` path maps to a registered route in `router/index.js`, and all protected routes enforce `meta.requiresAuth` + `meta.roles` while keeping `not_found` publicly accessible without hiding chrome in `App.vue`.
3. **Structural, A11y & Contract Parity**: Full-repo `HTMLParser` and import-resolution passes establish syntactic soundness and zero unresolved imports across all 67 `.vue` and 25 `.js` files, while programmatic comparison against `models.py` and `schemas.py` confirms exact M3–M5 field-length and rollback parity.

---

## 3. Caveats

- **`node` / `npm` absent on host**: `which node npm` confirmed neither runtime is installed locally, so `npm ci && npm run build` and live browser/Playwright execution could not be performed here and remain required in `M7_validation_certification` on a Node-equipped host or CI runner.

---

## 4. Conclusion

**CONFIRM** — Empirical verification across `safeRedirect.js`, `router/index.js`, `App.vue`, `NotFound.vue`, `axios.js`, `login.vue`, `detalle-paquete.vue`, `detalle-producto.vue`, all 67 `.vue` and 25 `.js` files under `frontend_project/src/`, `frontend_project/index.html`, and backend contracts (`autenticacion/models.py`, `autenticacion/schemas.py`, `autenticacion/operaciones_pedidos.py`) confirms all `M6b_p1_frontend` deliverables and M3–M5 carry-forwards are cleanly implemented with zero blocking bugs, `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `versionamiento.py check` passing (`5.28.1`), and all 22 unit tests passing.

---

## 5. Verification Method

Re-runnable directly in `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main` (expect `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and `git branch --show-current` (expect `docs/mej-005-pagos`).
2. `python3 scripts/versionamiento.py check` (expect `Versión consistente: 5.28.1`).
3. `python3 -m unittest discover -s tests -v` (expect `Ran 22 tests ... OK`).
4. Run Python `HTMLParser` + import resolver + link/pattern scanner + `models.py`/`schemas.py` parity assertions against `frontend_project/index.html` and `frontend_project/src/**`.
5. On a Node-equipped runner (`M7_validation_certification`): `cd frontend_project && npm ci && npm run build` (must exit `0`).
   - **Invalidation conditions**: Any failure in `npm ci && npm run build`, any divergence in `git rev-parse main`, or any regression in `tests/`.

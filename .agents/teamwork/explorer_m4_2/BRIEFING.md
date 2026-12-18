# BRIEFING — 2026-12-04T23:47:00Z

## Mission
Read-only investigation for Milestone `M4_liquidacion_catalogo_carrito` (`P0-07` Part A): analyze `useCatalogo.js`, `detalle-paquete.vue`, and backend flexible date / package detail / cart handling, producing exact disjoint file-by-file change specs and test cases.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_2/
- Original parent: 65858150-bd1e-4e85-9765-4f878f0d54b9
- Milestone: M4_liquidacion_catalogo_carrito

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any source files
- Never touch or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- Do NOT touch cancellation policy copy unless required by `P0-07` (document cancellation copy lines separately for `M5_auth_legal_mocks`)
- Keep backend vs frontend ownership disjoint in change specifications

## Current Parent
- Conversation ID: 65858150-bd1e-4e85-9765-4f878f0d54b9
- Updated: 2026-12-04T23:47:00Z

## Investigation State
- **Explored paths**:
  - `.agents/teamwork/ORIGINAL_REQUEST.md`, `PROJECT.md`, `INFORME_DIAGNOSTICO.md`, `review_verdict_report.md`
  - `frontend_project/src/composables/useCatalogo.js`, `useCarrito.js`, `utils/fechaColombia.js`
  - `frontend_project/src/views/detalle-paquete.vue`, `detalle-producto.vue`, `catalogo.vue`, `carrito.vue`, `pago.vue`, `home.vue`, `checkout-viajeros.vue`
  - `frontend_project/src/components/catalogo/tarjeta-tour.vue`, `tarjeta-producto.vue`
  - `autenticacion/views.py`, `serializers.py`, `compras.py`, `models.py`, `urls.py`, `tests.py`
- **Key findings**:
  1. `useCatalogo.js:20,135` omits `itemsCarrito` in `useCarrito()` destructuring (`ReferenceError`), fails to pass `cantidad` or `stock`, ignores server HTTP 4xx/5xx errors while showing success toast, and races with `agregarItem`'s `PATCH` when item already exists.
  2. `detalle-paquete.vue` declares `fechaElegida`, `watch(fechaElegida)`, `consultarCupos`, and `hoy`, but has NO flexible date selector in template and hardcodes `fecha_reserva: null` for `flexible` tours (`227-229`). `detalle-producto.vue:62-71` omits `stock` and `await`.
  3. Backend `CarritoView.post` (`views.py:978`) calls `fecha_item()` which rejects `fecha_reserva: null` on flexible packages with HTTP 400 despite `Items.fecha_reserva` allowing `NULL` and `carrito.vue` supporting deferred date picking; `CarritoView.post`/`patch` also omit `calcular_cupos_disponibles` capacity checks for packages.
  4. Cancellation copy lines (`detalle-paquete.vue:697`, `carrito.vue:566`) documented separately for M5.
- **Unexplored areas**: None within `P0-07` Part A scope (`useCarrito.js`/`carrito.vue`/`login.vue`/`signup.vue` internals belong to Part B / `explorer_m4_1`).

## Key Decisions Made
- Recommend dual fix for flexible dates: restore the `+7d` flexible date picker + live cupos check in `detalle-paquete.vue` AND allow `fecha_reserva: None` in `CarritoView.post`/`patch` for `flexible` packages while keeping strict `fecha_item()` enforcement in `procesar_compra()` (`compras.py`).
- Keep backend (`autenticacion/**`) and frontend (`frontend_project/src/**`) file ownership strictly disjoint across M4 workers.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_2/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_2/BRIEFING.md` — Persistent working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_2/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_2/handoff.md` — 5-component investigation & change specification report

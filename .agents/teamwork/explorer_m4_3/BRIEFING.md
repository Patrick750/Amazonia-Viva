# BRIEFING — 2026-12-04T23:52:00Z

## Mission
Investigate P0-07 Part B (`useCarrito.js`, `carrito.vue`, `login.vue`, `signup.vue`, and backend `GET /api/carrito/` + cart APIs) for Milestone `M4_liquidacion_catalogo_carrito` and produce exact file-by-file change specifications and test cases.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_3/
- Original parent: 65858150-bd1e-4e85-9765-4f878f0d54b9
- Milestone: M4_liquidacion_catalogo_carrito

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any source files
- Never touch or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- Do NOT mix M5 (email verification / T&C checkbox / RNT) into M4; only P0-07 `email` persistence for cart isolation

## Current Parent
- Conversation ID: 65858150-bd1e-4e85-9765-4f878f0d54b9
- Updated: 2026-12-04T23:52:00Z

## Investigation State
- **Explored paths**:
  - `frontend_project/src/composables/useCarrito.js`, `useCatalogo.js`
  - `frontend_project/src/views/carrito.vue`, `login.vue`, `signup.vue`, `pago.vue`, `checkout-viajeros.vue`, `detalle-paquete.vue`, `detalle-producto.vue`, `catalogo.vue`
  - `frontend_project/src/components/header.vue`, `App.vue`, `api/axios.js`, `utils/fechaColombia.js`, `router/index.js`
  - `autenticacion/views.py`, `serializers.py`, `compras.py`, `models.py`, `permissions.py`, `tests.py`
- **Key findings**:
  1. `SerializersLogin` returns `usuario.email` (`serializers.py:125`), but `login.vue:27-35` and `signup.vue:174-182` omit saving `email` in `localStorage`; `axios.js:42` omits removing `email` on 401 refresh failure.
  2. `CarritoItemDetailSerializer.get_stock` (`serializers.py:791-795`) returns `capacidad` instead of `calcular_cupos_disponibles` for packages, and omits `disponible`; `useCarrito.js:75-89` omits `stock` entirely on hydration.
  3. `CarritoView.post` (`views.py:978`) rejects `flexible` tours with `fecha_reserva: null` and omits package cupos validation; `CarritoView.patch` (`views.py:985-997`) omits package cupos validation.
  4. `carrito.vue:75-79` applies `+7 días` to ALL tours (blocking `fijo` tours <7 days away), has JS `null >= 0` coercion bugs when `cuposStatus[uuid].cupos === null`, and `irAPago` never checks `productosSeleccionados` stock or `fijo` `stock`.
- **Unexplored areas**: None within P0-07 Part B scope.

## Key Decisions Made
- Disjoint backend (`autenticacion/**`) vs frontend (`frontend_project/src/**`) change specs documented in `handoff.md`.
- Explicitly flagged Part A (`useCatalogo.js` / `detalle-paquete.vue` / `detalle-producto.vue`) interface alignment without mixing M5 scope.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_3/DISPATCH.md` — dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_3/progress.md` — liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_3/handoff.md` — 5-component analysis & exact specs

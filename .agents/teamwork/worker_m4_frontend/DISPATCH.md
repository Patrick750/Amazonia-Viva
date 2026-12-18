## 2026-12-04T23:46:35Z

Sender: `65858150-bd1e-4e85-9765-4f878f0d54b9`
Role: `worker_m4_frontend` (`teamwork_worker`)
Milestone: `M4_liquidacion_catalogo_carrito` (`P0-06` + `P0-07` frontend)
Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m4_frontend/`

Exclusive File Ownership (9 files only):
1. `frontend_project/src/views/liquidacion.vue`
2. `frontend_project/src/composables/useCatalogo.js`
3. `frontend_project/src/views/detalle-paquete.vue`
4. `frontend_project/src/views/detalle-producto.vue`
5. `frontend_project/src/composables/useCarrito.js`
6. `frontend_project/src/views/carrito.vue`
7. `frontend_project/src/views/login.vue`
8. `frontend_project/src/views/signup.vue`
9. `frontend_project/src/api/axios.js`

Constraints:
- Do NOT touch/checkout/merge/rebase/reset/rewrite `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos`.
- Do NOT modify backend files.
- Do NOT modify cancellation copy at `detalle-paquete.vue:697` or `carrito.vue:566`, and do NOT add M5 T&C/email-verification UI.
- Implement all frontend specs from `explorer_m4_1` (§4 Track B), `explorer_m4_2` (§4.2), and `explorer_m4_3` (§4 B1–B5).
- Verify Vue SFC tags, JS syntax/brace/quote balance, zero `pse` references in `liquidacion.vue`, `git rev-parse main`, and `npm ci && npm run build` if node/npm available.

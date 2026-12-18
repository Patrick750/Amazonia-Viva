# DISPATCH

## 2026-12-10T20:02:52Z

Sender: `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`
Role: `explorer_m6b_3` (`teamwork_explorer`)
Milestone: `M6b_p1_frontend` (Wave 3, Step a — Error Surfacing, A11y, Simulated States & M3-M5 Frontend Carry-Forwards)

Scope:
1. Silent error swallowing & user feedback: `experiencias-dashboard.vue`, `GestionReservas.vue`, `productos.vue`, `paquetes.vue`, `MisExperiencias.vue`.
2. Accessibility (`P1-10` / `P1-02`): non-semantic clickable `<div>`/`<span>` buttons or missing `aria-label`/keyboard handlers in those views and key interactive components.
3. Simulated/static claims removal: search for and inspect `STATE_TIMELINE` or any remaining simulated/static claims across `frontend_project/src/**`.
4. M3–M5 Frontend Carry-Forwards:
   - `pago.vue`: `maxlength` on shipping inputs (`envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad`) matching `Venta` model `max_length`.
   - `liquidacion.vue:225`: unused `montoParsed` (and verify `liquidacion.vue:1016` placeholder).
   - `detalle-paquete.vue:248-265`: `errorCupos` check for `fijo`.
   - `carrito.vue:44-60`: `cuposStatus` refresh on `PATCH` rollback.
   - `signup.vue`: `#tourist-phone` (`line 445`) inline `MensajeErrorTelefono` slot & `#agency-name`/`#company-name` (`454-464`) `maxlength="50"` + `nombre_agencia`/`nombre_empresa` error keys in `errorGeneral`.

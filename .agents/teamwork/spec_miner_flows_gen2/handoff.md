# Handoff Report — `spec_miner_flows_gen2` (Hard Handoff)

**Entregable principal**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/flows_inventory.md`

---

## 1. Observation

1. **Documentación y configuración base**:
   - `VERSION` (`5.28.1`), `README.md`, `frontend_project/README.md`, `AGENTS.md`, `documentacion/plan-mejoras-sistema.md`, `documentacion/plan-seguridad.md` y `documentacion/seguridad-implementada.md` describen los módulos del sistema.
   - `documentacion/seguridad-implementada.md:86,109` deja constancia explícita de que las pruebas E2E en sandbox Wompi y el cron operativo de expiración (`expirar_pedidos`) están pendientes.
   - `amazoniaviva/settings.py:43-47` fija por defecto `CHECKOUT_MODE='disabled'`, `ALLOW_WITHDRAWALS=False` y `PAYMENT_PROVIDER='none'`, y configura SMTP en `settings.py:25-32`.
2. **Superficie de rutas**:
   - `amazoniaviva/urls.py:22-25` expone `admin/`, `api/`, `api/schema/`, `api/docs/`; `autenticacion/urls.py:27-110` define 61 endpoints API.
   - `frontend_project/src/router/index.js:27-198` define las vistas activas sin ruta fallback 404. Desde componentes UI se enlaza a rutas inexistentes en el router: `/configuraciones` (`header.vue:245-248`), `/auth/register` (`home.vue:499`), `/mis-reservas` (`feedback-experiencia.vue:79`), `/panel/perfil-empresa` (`VentasProveedor.vue:83`) y `href="#"` para Términos y Privacidad (`footer.vue:77-78`).
3. **Desalineaciones UI ↔ Backend observadas directamente en código**:
   - **Carrito (`useCatalogo.js:129-141`, `detalle-paquete.vue:226-228`, `useCarrito.js:11-14,75-89`, `carrito.vue:76-85,342,357`, `views.py:943`, `compras.py:21-32`)**: `useCatalogo.js:133` referencia `itemsCarrito.value` no definido; `detalle-paquete.vue:226-228` envía `fecha_reserva: null` para paquetes flexibles mientras `compras.py:21-32` rechaza fecha nula; `useCarrito.js:11-14` usa `localStorage.getItem('email')` nunca seteado en `login.vue:27-34` ni `signup.vue:174-181`, y no copia `stock` en `cargarDesdeBackend()`; `carrito.vue:76-85` aplica la restricción de +7 días también a tours `fijo`.
   - **Checkout y envío (`pago.vue:46-52,101-109,164-186,427,442,535-547`, `models.py:416-434`)**: la dirección de envío obligatoria en UI se borra de `sessionStorage` sin enviarse en `POST api/venta/procesar/`, `Venta` no tiene campos de dirección y `pago.vue:427` muestra `"Costo de Envío: Por cotizar"`.
   - **Cancelaciones, reembolsos y pedidos pendientes (`views.py:1635-1638,1788,1823,2019,2209-2268`, `mis-productos.vue:64-74`, `mis-reservas.vue:570-575`, `detalle-paquete.vue:696`, `carrito.vue:572`)**: la UI promete cancelación 24h en ficha/carrito y reembolso escalonado hasta 3 días en checkout/reservas, mientras `views.py:1788` responde `"La devolución monetaria requiere conciliación"` sin integración de reversión. `MisReservasView`, `MisProductosTuristaView`, `GestionLogisticaAgenciaAPIView` y `GestionLogisticaProveedorAPIView` no filtran `venta__estado_pago='Pagado'`, y `MisProductosTuristaView` calcula una línea temporal fija (`STATE_TIMELINE` 15h-45h).
   - **Ventas proveedor (`VentasProveedor.vue:42-47,75-76`, `operaciones_pedidos.py:24-26`)**: `TAB_STATE_MAP` omite `'Llegó'` y `'Rechazado'` (desaparecen de todas las pestañas) y `NEXT_STATE_MAP` expone transiciones (`Devuelto`, `Reembolsado`) rechazadas por backend.
   - **Liquidación (`liquidacion.vue:148,336,733,785-802`, `vistas_liquidacion.py:108-136,266-282,306-308,389`)**: UI lee `saldos.retiros_realizados`, `.error` y `.estimado` inexistentes en el backend, y omite campos obligatorios (`numero` en transferencia; `cuenta` y `titular` en Nequi/Daviplata) exigidos por `SolicitudRetiroSerializer`. Backend anuncia `'pse'` en `metodos_retiro` aunque el serializer lo prohíbe, y usa `getattr(empresa, 'nombre_proveedor', ...)` sobre `Proveedor` (`models.py:46` usa `nombre_empresa`).
   - **Catálogo público (`views.py:771-847`, `serializers.py:779-807`, `catalogo.vue`, `home.vue`)**: `CatalogoTours` pagina a 20 ítems pero `catalogo.vue` y `home.vue` filtran en cliente sobre la primera página; `DetalleTourPublico` no devuelve comentarios individuales ni conteo de reseñas.
   - **Mocks, datos estáticos y flujos ausentes**: `VerificarCredenciales` (`views.py:1515-1568`) es mock sobre `datos_gobierno.json` con `sleep(2)`; `home.vue:94-99,489`, `footer.vue:81` y `dashboard.vue:59-181` contienen cifras o respaldos estáticos; no existen flujos de recuperación de contraseña, verificación de email, cambio/baja de cuenta ni páginas de Términos/Privacidad.
4. **Integridad del repositorio**: `git status --short` muestra exclusivamente `?? .agents/`.

---

## 2. Logic Chain

1. Un flujo operativo con clientes reales exige continuidad completa entre interfaz, contrato HTTP/JSON, persistencia en base de datos, pasarela/comunicaciones y respaldo legal/operativo.
2. Contrastando las observaciones (1)-(3):
   - Los flujos de **gestión interna de paquetes/productos (MEJ-003)** y **recorridos GPS offline + grupo (MEJ-001)** presentan coherencia punta a punta (`COMPLETO`).
   - En cambio, los flujos centrales de **conversión, posventa y liquidación** presentan rupturas concretas en el contrato UI↔Backend (carrito con `ReferenceError` y `fecha_reserva: null`, pérdida de dirección de envío en `pago.vue`, desaparición de pedidos `'Llegó'` en `VentasProveedor.vue`, error 400 sistemático al solicitar retiros en `liquidacion.vue` y filtrado en cliente sobre paginación parcial de tours).
   - Además, faltan capacidades esenciales para clientes reales (recuperación de contraseña, verificación de correo, Términos/Privacidad reales, reembolsos en pasarela, cálculo de envío) y los controles de pago/expiración en producción (`CHECKOUT_MODE`, sandbox Wompi, cron `expirar_pedidos`) permanecen desactivados o sin verificación E2E.

---

## 3. Caveats

- Inspección estática de solo lectura: no se levantó servidor Django/Vite ni se ejecutaron pruebas de navegador o sandbox Wompi contra PostgreSQL.
- El diagnóstico refleja el estado exacto del árbol de trabajo en la versión `5.28.1` al momento de la revisión (`2026-11-20T20:39:46Z`).

---

## 4. Conclusion

**Amazonia Viva (`v5.28.1`) NO está lista para operar con clientes reales sin remediación previa**, aunque sus módulos técnicos recientes (MEJ-001 y MEJ-003) están sólidamente implementados. Del total de **21 flujos principales evaluados** en `flows_inventory.md`:
- **3 `COMPLETO`**: Logout, CRUD/Carga masiva de paquetes y productos (MEJ-003), Recorridos GPS offline + grupo (MEJ-001).
- **3 `ROTO`**: Carrito (`useCatalogo.js`/`useCarrito.js`/`carrito.vue`), Tablero de ventas proveedor (`VentasProveedor.vue`) y Liquidación/Retiros (`liquidacion.vue`).
- **3 `AUSENTE`**: Recuperación de contraseña, cambio/baja de cuenta, y páginas legales/privacidad/404.
- **3 `SIMULADO` / mixto**: Verificación legal RUES/RNT (`datos_gobierno.json`), ETA de envío de productos (`STATE_TIMELINE`) y KPIs fallback en dashboard/home.
- **9 `PARCIAL` / bloqueado**: Login (sin `email`), Registro (sin verificación de correo), Catálogo (filtros sobre 20 ítems), Detalle tour (sin reseñas y con texto de cancelación contradictorio), Checkout/Envío (dirección descartada), Pagos Wompi (`CHECKOUT_MODE='disabled'` por defecto y sin E2E/cron verificado), Mis Reservas (sin filtro `Pagado` ni reembolso automático), Gestión Logística Agencia (sin filtro `Pagado`) y Experiencias (enlace roto `/mis-reservas`).

---

## 5. Verification Method

1. Inspeccionar la matriz completa, contratos y referencias en:
   `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/flows_inventory.md`
2. Verificar manualmente las discrepancias citadas en los archivos fuente del repositorio, por ejemplo:
   - `frontend_project/src/router/index.js` vs enlaces en `header.vue:245-248`, `home.vue:499`, `feedback-experiencia.vue:79`, `VentasProveedor.vue:83`.
   - `frontend_project/src/composables/useCatalogo.js:129-141` y `detalle-paquete.vue:226-228` vs `autenticacion/compras.py:21-32`.
   - `frontend_project/src/views/pago.vue:164-186` vs `autenticacion/models.py:416-434`.
   - `frontend_project/src/views/liquidacion.vue:336,785-802` vs `autenticacion/vistas_liquidacion.py:108-136,266-282`.
   - `frontend_project/src/components/perfil/VentasProveedor.vue:42-47,75-76` vs `autenticacion/operaciones_pedidos.py:24-26`.
3. Confirmar que el repositorio no fue alterado ejecutando:
   `git status --short` (debe reportar únicamente `?? .agents/`).

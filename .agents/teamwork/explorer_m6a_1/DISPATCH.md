# Dispatch Log

## 2026-12-10T20:02:43Z
Sender: `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`

You are `explorer_m6a_1` (`teamwork_explorer`) for Milestone `M6a_p1_backend_ops` (Wave 3, Step a — Backend P1 Security, Uploads, Endpoints & M2-M5 Carry-Forwards).

**Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/`

**Investigation Scope**:
Investigate and produce an exact, line-numbered implementation plan for `worker_m6a` covering:
1. `DetalleFeedbackView` (`autenticacion/views.py` / `vistas_experiencias.py` / `urls.py`): enforce `IsComprador`, check paid/completed order status, and eliminate `MultipleObjectsReturned` crashes.
2. Upload, ZIP & Excel Hardening (`autenticacion/`): magic-byte/MIME + file size validation on uploads, bounded ZIP streaming/decompression limits (zip-bomb protection), Excel `read_only=True` + row/cell/size limits + MEJ-003 validation.
3. `DashboardKPIsView` & Postventa: query parameter validation (`months`/`month`/`year`) + `TruncMonth` naive date handling (`M3` note), postventa return window enforcement.
4. Throttles & Auth Hardening: `CredentialsThrottle` proxy IP extraction (`X-Forwarded-For` / `REMOTE_ADDR` safety) & auth throttles (`autenticacion/throttles.py`), plus `M5` carry-forward (`autenticacion/views.py:126` `VerificarEmail.post` and `views.py:1849` `ConfirmarPasswordView.post` guarding `isinstance(request.data, dict)`).
5. M2–M4 Backend Carry-Forwards:
   - `vistas_experiencias.py:186` stale comment
   - `FavoritoView.post` int32 upper bound & `.isascii()`
   - `ExportarDespachoProveedorAPIView` float `paquete_id` & `ExportarManifiestoAgenciaAPIView` date/month validation
   - `views.py:2385` (`GestionAnularSalidaAgenciaAPIView`) `estado_pago` pre-filter
   - `vistas_liquidacion.py:321-338` (`SolicitudRetiroSerializer` length caps `numero`/`tipo_cuenta <= 50`, `banco`/`cuenta <= 100` + `.isascii()` on wallet `cuenta`).

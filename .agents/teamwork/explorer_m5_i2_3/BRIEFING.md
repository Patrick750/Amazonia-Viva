# BRIEFING — 2026-12-10T19:48:00Z

## Mission
Investigate `reviewer_m5_2` Finding 1 (Major: `GestionReservas.vue` `COP 0` on null `monto_reembolso`), Finding 2 (Minor: `signup.vue` `429` & field error surfacing), and Finding 3 (Minor: `GestionReservas.vue` optimistic `unshift`), plus check other frontend files for `formatCurrency(val || 0)` or null-coercion bugs on M5 fields.

## 🔒 My Identity
- Archetype: `teamwork_explorer` (`explorer_m5_i2_3`)
- Roles: Read-only investigation & synthesis
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_3/`
- Original parent: `34e6718c-050d-421c-bc0d-56c8b2a6d225`
- Milestone: `M5_auth_legal_mocks` (Iteration 2)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repo files
- Only write metadata files inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_3/`
- Do NOT touch or alter `main` branch

## Current Parent
- Conversation ID: `34e6718c-050d-421c-bc0d-56c8b2a6d225`
- Updated: 2026-12-10T19:48:00Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `reviewer_m5_2/handoff.md`, `orchestrator_remediation_gen5/PROJECT.md`, `frontend_project/src/components/perfil/GestionReservas.vue`, `autenticacion/views.py`, `autenticacion/serializers.py`, `autenticacion/throttles.py`, `frontend_project/src/views/signup.vue`, `login.vue`, `recuperar-password.vue`, `restablecer-password.vue`, `verificar-email.vue`, `mis-reservas.vue`, `mis-productos.vue`, `pago.vue`, `dashboard.vue`, `InformacionAvanzada.vue`, `perfil-empresa.vue`, `perfil-turista.vue`, `VistaPerfilPublico.vue`
- **Key findings**:
  1. `GestionReservas.vue:393,395,420,845`: `formatCurrency(val || 0)` coerces `null` `monto_reembolso` (returned by `GestionLogisticaAgenciaAPIView` for `cancelado_por='Turista'`) to `COP 0` under `'VALOR RESERVA (VER POLÍTICA)'`. Exact fix designed: update label to `'REEMBOLSO SEGÚN POLÍTICA'`, guard on `cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined`, render `'Por conciliar'` / `'Según política'` on desktop & mobile.
  2. `GestionReservas.vue:767-773`: `confirmarAnulacion()` optimistic `unshift` lacks `estado: 'Rechazado', cancelado_por: 'Agencia'`. Exact fix designed.
  3. `signup.vue:284-297`: catch block lacks `error.response?.status === 429` check and omits `data?.detail`, `data?.username?.[0]`, `data?.numero_identidad?.[0]`, `data?.numero_telefonico?.[0]` (plus inline field error refs sync). Exact fix designed matching `login.vue`/`recuperar-password.vue`/`restablecer-password.vue`.
  4. Global grep across `frontend_project/src/` confirms no other M5 file has a `formatCurrency(val || 0)` or null-coercion bug on M5 fields.
- **Unexplored areas**: Runtime Vite build / Django test execution (absent in container).

## Key Decisions Made
- Recommend `'Por conciliar'` when `monto_reembolso` is `null`/`undefined` under `'REEMBOLSO SEGÚN POLÍTICA'` (desktop) and `'Según política'` / `'Por conciliar'` on mobile, preserving `formatCurrency` behavior for numeric `0` values via explicit `!== null && !== undefined` guard at call sites.
- Sync backend `400` field errors to inline refs (`MensejeErrorEmail`, `MensejeErrorUsername`, `MensajeErrorIdentidad`, `MensajeErrorTelefono`, `MensajeErrorContraseña`, `MensajeErrorTerminos`) in addition to `errorGeneral.value` fallback chain and `429` handling.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_3/DISPATCH.md` — Recorded dispatch instructions
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_3/BRIEFING.md` — Working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_3/progress.md` — Heartbeat log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_3/handoff.md` — Final 5-component investigation & remediation design report

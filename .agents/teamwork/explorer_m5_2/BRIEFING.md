# BRIEFING — 2026-12-08T17:42:00Z

## Mission
Investigate `P0-10` (Mock `VerificarCredenciales`, `datos_gobierno.json`, `(Simulación)` UI, and `dashboard.vue` demo fallback KPIs) and design a clean removal & replacement specification for `M5_auth_legal_mocks`.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: explorer_m5_2 (read-only investigator & synthesizer)
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_2/
- Original parent: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Milestone: M5_auth_legal_mocks

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository files
- Only write agent metadata inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_2/`
- Target branch: `docs/mej-005-pagos`

## Current Parent
- Conversation ID: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Updated: 2026-12-08T17:42:00Z

## Investigation State
- **Explored paths**:
  - `autenticacion/views.py` (1-250, 587-850, 1091-1700), `autenticacion/urls.py`, `autenticacion/fixtures/datos_gobierno.json`
  - `autenticacion/models.py` (1-120), `autenticacion/serializers.py` (1-250, 440-620, 750-1030), `autenticacion/tests.py`
  - `frontend_project/src/components/perfil/InformacionAvanzada.vue`, `frontend_project/src/views/perfil-empresa.vue`, `frontend_project/src/views/perfil-turista.vue`, `frontend_project/src/components/perfil/VistaPerfilPublico.vue`
  - `frontend_project/src/components/dashboard.vue`, `frontend_project/src/views/signup.vue`, `frontend_project/src/views/experiencias-dashboard.vue`, `frontend_project/src/composables/useUserStats.js`
  - `frontend_project/src/components/catalogo/tarjeta-tour.vue`, `tarjeta-producto.vue`, `frontend_project/src/components/footer.vue`, `frontend_project/src/router/index.js`
- **Key findings**:
  - `VerificarCredenciales` (`autenticacion/views.py:1586-1639`, `urls.py:10,65`) sleeps 2s and reads `autenticacion/fixtures/datos_gobierno.json` (3 dummy entries per type).
  - `InformacionAvanzada.vue:12,51,220,242` displays `"Verificador RUES / RNT (Simulación)"`, blocks direct input on `nit`/`rnt`/`rut`, and only saves via the mock endpoint.
  - `signup.vue` does NOT call `verificar-credenciales/` or collect NIT/RNT/RUT; it only checks uniqueness via `api/verificaremail/`.
  - `CatalogoTours`/`CatalogoProductos` (`views.py:647,800`) and `tarjeta-tour.vue:91` / `tarjeta-producto.vue:48` / `VistaPerfilPublico.vue:155,216-221` / `perfil-empresa.vue:34` claim `"Verificación legal"` / `"Perfil verificado"` from self-reported (even empty `""`) `nit`/`rut`/`rnt`.
  - `dashboard.vue` lives at `frontend_project/src/components/dashboard.vue` (not `views/dashboard.vue`), embeds hardcoded `roleConfigs` demo KPIs (`$45.680.000`, `$28.340.000`, etc.), defaults unknown roles to `proveedor`, and silently swallows API errors.
  - Zero tests in `autenticacion/tests.py` reference `VerificarCredenciales` or `datos_gobierno.json`.
- **Unexplored areas**: None within assigned `P0-10` mock/demo KPI scope.

## Key Decisions Made
- Recommend full removal of `/api/verificar-credenciales/`, `VerificarCredenciales`, and `datos_gobierno.json`, paired with direct `PATCH /api/perfil/` format-validated registration + truthful non-simulated UI in `InformacionAvanzada.vue` and honest badge semantics.
- Recommend stripping all numeric/trend fallbacks from `dashboard.vue` and adding explicit loading/error/retry/empty/role states.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_2/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_2/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_2/handoff.md` — Final specification & evidence report

# Soft Handoff — `orchestrator_remediation_gen3` → `orchestrator_remediation_gen4`

## Milestone State
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`).
- **Active Working Branch**: `docs/mej-005-pagos`.
- **`M1_infra_secrets` (Oleada 1: `P0-11`, `P0-12`, `P0-03` infra)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md`.
- **`M2_data_detalles_venta` (Oleada 1: `P0-08`, `P1-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen3/GATE_STATUS.md` (`reviewer_m2_1_r2`: APPROVE, `reviewer_m2_2_r3`: APPROVE, `challenger_m2_1_r2`: CONFIRM, `challenger_m2_2_r2`: CONFIRM, `auditor_m2_r3`: CLEAN).
- **`M3_checkout_wompi_tz` (Oleada 2: `P0-01`, `P0-02`, `P0-03` queries, `P0-04`, `P0-05`)**: **IN_PROGRESS — Iteration 1 Gate FAIL**:
  - Implementation completed cleanly by `worker_m3_backend_r3` and `worker_m3_frontend_r3`.
  - 4/5 verification tracks passed: `reviewer_m3_2` (**APPROVE**), `challenger_m3_1` (**CONFIRM**), `challenger_m3_2` (**CONFIRM**), `auditor_m3` (**CLEAN**).
  - `reviewer_m3_1` returned **REQUEST_CHANGES** due to a single blocking test defect:
    - **Major Finding (`autenticacion/tests.py:235-245`, `test_partial_cart_preserved`)**: Line 239 creates an active `Pendiente` order for `self.turista` with `payload(self.producto)`, and line 243 immediately calls `self.post_compra()` again under `override_settings(CHECKOUT_MODE='demo')` for the same `self.turista` and identical `huella`, which deterministically hits the `pendiente_igual` guard (`autenticacion/compras.py:128-138`) and returns `400` instead of `201`.
  - Non-blocking minor notes from M3 verification (fixable alongside `test_partial_cart_preserved` in M3 Iteration 2 or carried to M6a):
    - `autenticacion/schemas.py:16`: `EnvioCompraSerializer.apto` lacks `allow_null=True` (while `normalizar_envio` accepts `None`).
    - `autenticacion/compras.py:115-120`: `vencidas` query omits `.order_by('pk')` (and theoretical lock-order note on auto-release).
    - `autenticacion/views.py:2385` (`GestionAnularSalidaAgenciaAPIView`): pre-existing query omits `venta__estado_pago__in=('Pagado', 'Simulado')` pre-filter (safe via `cancelar_tour`, worth cleaning in `M6a`).
- **`M4_liquidacion_catalogo_carrito` (Oleada 2: `P0-06`, `P0-07`)**: **PLANNED** (blocked on M3 PASS).
- **`M5_auth_legal_mocks` (Oleada 2: `P0-09`, `P0-10`)**: **PLANNED** (blocked on M4 PASS).
- **`M6a_p1_backend_ops` & `M6b_p1_frontend` (Oleada 3)**: **PLANNED** (disjoint ownership, run in parallel after M5 PASS).
- **`M7_validation_certification` (Oleada 3)**: **PLANNED** (final validation & release readiness report).

## Active Subagents
- None. All 16/16 spawned subagents in gen3 have finished or been replaced.

## Pending Decisions & Constraints
1. **Critical Git Constraint**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
2. **Strict `Pagado` Decision**: M3 adopted strict `venta__estado_pago='Pagado'` across KPIs, operational lists, exports, experiencias, recorridos, and catalog counters (`P0-03`), while keeping active `Pendiente` `ReservaFecha` holds in `cupos_disponibles`.
3. **Host Runtime Absence**: `django`, `node`, and `npm` are not installed in this host sandbox; all workers/reviewers/challengers/auditors must verify via Python AST/regex/isolated unit simulations/SFC balance checks + `versionamiento.py check` + `tests/test_versionamiento.py`, without fabricating Django/Vite outputs, and `M7` must document the exact CI/staging commands.
4. **Minor Caveats Carried Forward to `M6a_p1_backend_ops` / `M7`**:
   - From M1: `.env.example` documenting `POSTGRES_*` & `BACKUP_*`; pre-commit `git rm --cached` commands for `db.sqlite3`/`__pycache__` (`.git` read-only in sandbox).
   - From M2: `vistas_experiencias.py:186` stale comment; `FavoritoView.post` int32 upper bound & `.isascii()`; `ExportarDespachoProveedorAPIView` float `paquete_id` check & `ExportarManifiestoAgenciaAPIView` date/month hardening.

## Remaining Work (Concrete Next Steps for `orchestrator_remediation_gen4`)
1. Initialize `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/` (`DISPATCH.md`, `BRIEFING.md`, `progress.md`, `PROJECT.md`, `GATE_STATUS.md`).
2. **Finish `M3_checkout_wompi_tz` Iteration 2**:
   - Run Explorer -> Worker -> 2 Reviewers -> 2 Challengers -> 1 Auditor (per Project Pattern Iteration Loop) scoped to the `reviewer_m3_1` `REQUEST_CHANGES` fix (`autenticacion/tests.py:235-245` `test_partial_cart_preserved` — e.g., liberate/cancel the pending order before the `demo` sub-step or use a distinct user/payload — plus optional minor cleanups `schemas.py:16` `allow_null=True` and `compras.py:115` `.order_by('pk')`), verifying zero regressions across all M3 files.
   - Close `M3_checkout_wompi_tz` as `PASS` in `GATE_STATUS.md` and `DONE` in `PROJECT.md`.
3. **Execute `M4_liquidacion_catalogo_carrito` (`P0-06`, `P0-07`)**:
   - `liquidacion.vue` + `vistas_liquidacion.py` (including `vistas_liquidacion.py` TZ & `'Reembolso'` mapping noted during M3 exploration!).
   - `useCatalogo.js:135`, `detalle-paquete.vue` + backend flexible date handling, `useCarrito.js` (`stock` hydration, per-user `email` isolation via `login.vue`/`signup.vue`), `carrito.vue` (`+7` days only for `flexible`!).
4. **Execute `M5_auth_legal_mocks` (`P0-09`, `P0-10`)**:
   - Email verification & password reset (migration `0022_*` + endpoints + Vue UI + tests), remove `VerificarCredenciales` mock & `(Simulación)` UI & `dashboard.vue` demo KPIs, add real `/terminos` & `/privacidad` pages + `signup.vue` checkbox + `footer.vue` links, configurable RNT, unified cancellation policy across backend & frontend.
5. **Execute Wave 3 (`M6a_p1_backend_ops` & `M6b_p1_frontend` in parallel, then `M7_validation_certification`)**, self-succeeding cleanly at 16 spawns as needed.

## Key Artifacts
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/GATE_STATUS.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/BRIEFING.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/progress.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_1/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m3_1/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m3_2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m3/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m3_backend_r3/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m3_frontend_r3/handoff.md`

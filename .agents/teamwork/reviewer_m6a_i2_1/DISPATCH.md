## 2026-12-12T15:26:18Z
You are `reviewer_m6a_i2_1`, the 1st independent `teamwork_reviewer` for `M6a_p1_backend_ops` Iteration 2 (Step c).

Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_i2_1/`
Parent Orchestrator Conversation ID: `11ae8c99-d735-49da-9ef3-9917475855e1`

MANDATORY INPUTS (READ FIRST):
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen7/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_1/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i2_1/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i2_2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a_i2/handoff.md`

CRITICAL CONSTRAINTS:
- Read-only review ONLY (do NOT modify source code or git state; only write metadata to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_i2_1/`).
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch is `docs/mej-005-pagos`.
- Update `progress.md` (`Last visited: ...`) and write your complete structured review & adversarial critique (explicitly issuing `Verdict: APPROVE` or `Verdict: REQUEST_CHANGES`) to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_i2_1/handoff.md`, then notify parent via `send_message`.

TASK OBJECTIVE:
Review and adversarially stress-test `worker_m6a_i2`'s Iteration 2 backend & test fixes (and verify Iteration 1 M6a backend changes remain intact):
1. `autenticacion/tests.py`:
   - Verify `DetalleFeedbackHardeningTests` (`3641-3719`) no longer inserts duplicate `ExperienciaCalificacion` rows violating `exp_calificacion_unica_detalle`, properly tests sequential `POST` updates (`2.00` -> `4.00`), and cleanly tests `qs.count() > 1` deduplication via `MagicMock` on `select_for_update` without leaving leaked patch state or violating constraints.
   - Verify `DeploySecuritySettingsTests` (`4160`) uses a >=50 char `SECRET_KEY` with >=5 distinct characters (passing `security.W009` and all `security.W*`/`E*` checks).
   - Verify all newly added tests in `UploadZipAndExcelValidationTests` and `EndpointValidationAndCarryForwardTests` (XFF edge cases, non-dict `['bad']` `400`, `imagenes_eliminar` JSON `200`, template `GET`, corrupted `.xlsx` `400`, `2147483648` overflow rejection) match the exact view signatures, URL routes, and assertions.
2. `autenticacion/throttles.py`:
   - Verify `_parse_ip` and `CredentialsThrottle.get_ident` (`43-69`): confirm malformed leftmost XFF hops do NOT fall back to `REMOTE_ADDR`, malformed trusted rightmost hops DO fall back to normalized `remote_ip`, `ipv4_mapped` addresses unwrap properly, IPv6 normalizes properly, and `TRUSTED_PROXY_COUNT <= 0` skips XFF.
3. `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/compras.py`:
   - Verify `isinstance(request.data, dict)` + scalar `nombre_val` in `NewPack.post` & `UpdatePack.put`; `isinstance(..., dict)` in `ProcesarPagoView.post` & `procesar_compra`; `isinstance(request.data, dict)` & `getlist` vs `.get()` in `ProductosAPIView.post` & `ProductoDetalleAPIView.put`; `try ... finally: wb.close()` & `except Exception:` in `CargaMasivaProductosAPIView.get`; int32 `> 2147483647` bounds on `stock` & `capacidad`; corrupted `.xlsx` XML error handling returning HTTP `400` without swallowing `Http404`/`APIException`.
4. Run local checks (`git rev-parse main`, `git branch --show-current`, `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python AST parse across all non-scratch `.py` files) and verify ownership boundaries (`CatalogoTours`, `CatalogoProductos`, `VERSION`, `CHANGELOG.md`, `package*.json`, `README.md` line 3, `frontend_project/src/**` untouched by `worker_m6a_i2`).
5. Issue explicit verdict: **APPROVE** or **REQUEST_CHANGES**.

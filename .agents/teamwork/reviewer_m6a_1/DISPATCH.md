## 2026-12-10T20:23:22Z
You are `reviewer_m6a_1` (`teamwork_reviewer`) for Milestone `M6a_p1_backend_ops` (Wave 3, Step c — Backend Security, Endpoints & Tests Review).

**Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_1/`
Create this directory via your file tool when writing `progress.md` and `handoff.md`.

**MANDATORY READS FIRST**:
1. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` (read in full before starting)
2. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/PROJECT.md`
3. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/handoff.md`
4. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_3/handoff.md`
5. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a/handoff.md`

**CRITICAL CONSTRAINTS**:
- **DO NOT** touch, checkout, merge, rebase, reset, or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch must remain `docs/mej-005-pagos`.
- **DO NOT** modify any repository source files or test files — you are a read-only reviewer/adversarial critic.
- Update `progress.md` in your working directory with `Last visited: <UTC timestamp>` as you work.

**Objective & Scope**:
Independently review and adversarially challenge `worker_m6a`'s backend implementation and tests:
1. `autenticacion/uploads.py`, `serializers_productos.py`, `serializers.py`, `views.py` (`PerfilFotoView`, `CargaMasivaPaquetesAPIView`), `views_productos.py` (`CargaMasivaProductosAPIView`), `vistas_experiencias.py` (`SubirEvidenciaView`, `DetalleFeedbackView`, `DescargarEvidenciasZipView`): check magic-byte/MIME/Pillow verification, zip-bomb & path traversal defenses, `read_only=True` + `wb.close()`, `Decimal` pricing, MEJ-003 bulk validation, `IsComprador`, `select_for_update()` avoiding `MultipleObjectsReturned`, `SpooledTemporaryFile` + streamed Cloudinary URL checks.
2. `DashboardKPIsView` (`views.py`): `_parse_query_int` bounds, `TruncMonth`/`TruncDate` timezone-aware `start_dt_range` (no naive datetime comparison), `CatalogoTours`/`CatalogoProductos` contract preservation.
3. Postventa 5-business-day return window (`models.py`, `migrations/0023_detalles_venta_entregado_en.py`, `operaciones_pedidos.py`): migration `0023` dependency on `0022_*` & `models.py` match, `RETRACT_BUSINESS_DAYS = 5` calculation.
4. Throttles, Auth & `settings.py`: `TRUSTED_PROXY_COUNT` right-most `X-Forwarded-For` validation, `TokenRefreshThrottle`, `POST /admin/login/` throttle (leaving `GET /admin/login/` unthrottled for Docker healthcheck), `isinstance(request.data, dict)` guards across `VerificarEmail`, `ConfirmarPasswordView`, etc., `CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` `DEBUG` gating, plus M2–M4 carry-forwards (`FavoritoView`, `vistas_reportes.py`, `GestionAnularSalidaAgenciaAPIView`, `SolicitudRetiroSerializer`).
5. `autenticacion/tests.py`: verify `DEBUG=false` `@override_settings` on `SeedActividadesTests`, `RecorridosGpsTests`, `GrupoRecorridoTests`, `ImagenesPerfilTests`, `dt_timezone.utc` fix, valid PNG bytes in `ImagenesPerfilTests.imagen()`, and check ALL 6 new test classes for subtle runtime bugs (mock/import errors, wrong status codes, missing fields, throttle collisions, etc.).
6. Run available local checks (`git rev-parse main`, `git branch --show-current`, `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python AST parse on all `.py` files, and check if `django`/`Pillow`/`openpyxl` are installed — report accurately without fabricating).

**Output & Completion Criteria**:
- Write a complete Hard Handoff to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_1/handoff.md` with an explicit verdict (`**APPROVE**` or `**REQUEST_CHANGES**`), file:line evidence, and adversarial findings.
- Send a concise summary via `send_message` to `fd72f5ff-7c2b-4d12-acd9-76736ddae49b` citing the verdict and `handoff.md`.

## 2026-12-11T03:05:47Z
**Context**: Quota has reset and the server restarted (`2026-12-11T03:02:52Z`). Your previous run stopped on `429 RESOURCE_EXHAUSTED` before producing a review.
**Content**: Please execute your full `reviewer_m6a_1` review assignment from your initial prompt (`ORIGINAL_REQUEST.md`, `PROJECT.md`, `explorer_m6a_1/handoff.md`, `explorer_m6a_3/handoff.md`, `worker_m6a/handoff.md`), keeping `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and branch on `docs/mej-005-pagos`.
**Action**: Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_1/progress.md` and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_1/handoff.md` with your verdict (`APPROVE` or `REQUEST_CHANGES`) and notify `fd72f5ff-7c2b-4d12-acd9-76736ddae49b` via `send_message`.

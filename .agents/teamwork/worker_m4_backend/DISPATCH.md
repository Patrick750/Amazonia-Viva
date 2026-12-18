## 2026-12-04T23:46:34Z
Sender: `65858150-bd1e-4e85-9765-4f878f0d54b9`

Role: `worker_m4_backend` (`teamwork_worker`), backend implementation worker for Milestone `M4_liquidacion_catalogo_carrito` (`P0-06` + `P0-07` backend).
Exclusive file ownership:
1. `autenticacion/vistas_liquidacion.py`
2. `autenticacion/schemas.py`
3. `autenticacion/serializers.py`
4. `autenticacion/views.py`
5. `autenticacion/tests.py`

Do NOT modify any frontend files, `compras.py`, `models.py`, or migrations.
Never touch `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`); work strictly on `docs/mej-005-pagos`.

Tasks:
- Implement `explorer_m4_1` §4 Track A (`vistas_liquidacion.py`, `schemas.py`, `tests.py` `LiquidacionP006Tests`).
- Implement `explorer_m4_2` §4.1 & §4.3 and `explorer_m4_3` §4 A1–A3 (`serializers.py`, `views.py`, `tests.py` `CarritoPaquetesTests`).
- Verify with `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python `ast.parse` across `amazoniaviva/` and `autenticacion/`, `git rev-parse main`, and attempt `python3 manage.py check` / `test` honestly.

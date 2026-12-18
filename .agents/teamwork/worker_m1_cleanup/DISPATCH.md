# Dispatch — worker_m1_cleanup
Milestone: M1_infra_secrets (P0-11 working-tree removal of obsolete test/temp/scratch files)
Original Request: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md

## 2026-11-21T01:14:34Z
Sender: 308a5c8f-25c8-4389-b0ed-b3354831c667
Complete working-tree file cleanup for `M1_infra_secrets` (`P0-11`):
- Remove ONLY: `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `autenticacion/management/commands/reservar_hoy.py`, `scratch/` (keep `db.sqlite3` on disk).
- Verify via `ls` / `test ! -e`, run `git status --short` and `git rev-parse main`, run `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -p 'test_versionamiento.py'`, and Python `ast.parse` across ALL remaining `.py` files.
- Write `handoff.md` and notify parent.

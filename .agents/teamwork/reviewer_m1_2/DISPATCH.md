# Dispatch — reviewer_m1_2
Milestone: M1_infra_secrets (P0-12 & P0-03 Compose/Backup/Cron/Docs Review)
Original Request: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md

## 2026-11-21T01:19:29Z
Sender: 308a5c8f-25c8-4389-b0ed-b3354831c667
You are `reviewer_m1_2` (`teamwork_reviewer`) reviewing `M1_infra_secrets` (`P0-11`, `P0-12`, `P0-03` infra).
Review Focus (independent & adversarial):
1. Inspect `docker-compose.yml`: verify `5433:5432` removed, `db`/`scheduler`/`backup` isolated on `amazoniaviva-network` (`internal: true`), `proxy-network` only on `frontend` & `backend`, `HEALTHCHECK` on all 5 services (`scheduler` overriding Dockerfile's Gunicorn check!), `depends_on: condition: service_healthy`, `pg_dump` backup service + `postgres_backups` volume + retention, 1-minute `expirar_pedidos` scheduler loop with `$$` escaping, non-root execution, and `.github/workflows/deploy.yml` compatibility.
2. Inspect `documentacion/rotacion-y-purga-secretos.md` and `documentacion/seguridad-implementada.md`: verify zero real secret values leaked in docs, clear step-by-step rotation for Cloudinary/DB/SMTP/`SECRET_KEY`/VPS/SSH/Docker Hub/Wompi, `git-filter-repo` purge steps covering `fce7974`, `e99c488`, `db.sqlite3`, and `*.pyc` bytecode, and explicit instruction preserving `main` until maintenance window.
3. Verify the 7 obsolete test/temp/scratch paths are deleted from working tree and `git rev-parse main` is untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

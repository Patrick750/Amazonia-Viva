# Dispatch Assignment — auditor_integrity_gen2

- **Role**: Forensic Integrity and Clean-Repo Auditor (`teamwork_auditor`)
- **Working directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_integrity_gen2/`
- **Workspace root**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- **Authoritative request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Constraint**: SOLO LECTURA sobre el repositorio. NO modifiques, crees ni elimines archivos del proyecto fuera de `.agents/teamwork/auditor_integrity_gen2/`.

## 2026-11-20T20:58:11Z

Objetivo (Auditoría Forense de Integridad):
1. Integridad del repositorio durante la inspección: `git status --short`, `git diff --stat`, verificar que ningún archivo del proyecto haya sido modificado durante esta auditoría (`?? .agents/` únicamente o sin cambios en archivos rastreados).
2. Auditoría forense de autenticidad en el código de Amazonia-Viva (independiente de los reportes previos, leyendo código fuente directamente): verificar implementaciones auténticas vs stubs, mocks, facades o datos dummy expuestos en producción (`VerificarCredenciales` + `datos_gobierno.json`, `dashboard.vue` `roleConfigs`, `footer.vue` `RNT No. 12345`, `create_test_users.py` / `create_test_products.py`, `reservar_hoy.py`, `db.sqlite3` versionado, `temp_views_0891f6b.py`, `wompi.py`, `compras.py`, `operaciones_pedidos.py`, `vistas_liquidacion.py`, más búsqueda forense general).
3. Verificación cruzada (spot-check) de los hallazgos críticos reportados en Fase 1 (leyendo los 5 handoffs y verificando línea por línea en los archivos fuente del repo, además de `git cat-file -t fce7974 e99c488`, `versionamiento.py check`, etc.).

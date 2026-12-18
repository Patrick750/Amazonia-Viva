# Reporte de Ejecución de Comprobaciones y Evaluación de Pruebas — Amazonia Viva

**Agente**: `challenger_checks_gen2` (`teamwork_challenger`)  
**Fecha UTC**: 2026-11-20T20:15:00Z  
**Modo**: Inspección empírica de SOLO DIAGNÓSTICO (cero modificaciones al repositorio)  
**Rama / HEAD observada**: `docs/mej-005-pagos` (`5a6ba92`)

---

## 1. Integridad del Repositorio (`git status` Antes y Después)

### Antes de ejecutar comprobaciones
Comando:
```bash
git status --short
```
Código de salida: `0`  
Salida verbatim:
```text
?? .agents/
```

### Después de ejecutar comprobaciones
Comandos:
```bash
git status --short
git diff --stat
git status --porcelain --untracked-files=all | grep -v '^\?\? \.agents/' || echo "ONLY .agents/ untracked"
```
Código de salida: `0`  
Salida verbatim:
```text
?? .agents/
=== DIFF STAT ===
=== UNTRACKED CHECK ===
ONLY .agents/ untracked
```
**Conclusión de integridad**: Ningún archivo rastreado ni no rastreado del proyecto fue modificado, creado ni eliminado fuera de `.agents/`.

---

## 2. Descubrimiento Exhaustivo de Entornos, Herramientas y Scripts

### 2.1 Verificación de binarios en PATH y fuera del PATH estándar
Se verificó tanto el `PATH` actual como ubicaciones típicas fuera del `PATH` (`$HOME`, `~/.local`, `~/.nvm`, `~/.pyenv`, `~/.virtualenvs`, `/opt`, `/usr/local`, `/usr/bin`, `/var`, `/srv` y gestor de paquetes `pacman`):

Comandos ejecutados:
```bash
which python python3 node npm docker pytest ruff flake8 black mypy || true
ls -la .venv venv 2>/dev/null || true
ls -la "$HOME"
ls -la "$HOME/.local" "$HOME/.local/share" "$HOME/.local/bin" "$HOME/.config" 2>&1 || true
ls -la "$HOME"/.bashrc "$HOME"/.zshrc "$HOME"/.profile "$HOME"/.bash_profile "$HOME"/.zprofile 2>&1 || true
find / -maxdepth 4 \( -name "node" -o -name "npm" -o -name "npx" -o -name "nvm.sh" -o -name "pyvenv.cfg" -o -name "django-admin" -o -name "docker" -o -name "podman" -o -name "uv" -o -name "poetry" -o -name "conda" \) 2>/dev/null || true
find /usr /opt /home /var /srv -maxdepth 5 -iname "*django*" 2>/dev/null || true
ls -la /usr/bin/python* /usr/local/bin/* /opt/* 2>&1 || true
pacman -Q 2>/dev/null | grep -iE 'python|node|npm|docker|postgres|pip|venv' || true
```

Resultados empíricos observados:
- **OS**: CachyOS Linux (`Linux sandbox 7.3.3-1-cachyos`), `sqlite3` presente en `/usr/bin/sqlite3`, `psql` ausente.
- **Python**: `/usr/bin/python` -> `Python 3.14.9` (paquete `python 3.14.9-1`).
  - `python -m pip list` -> `/usr/bin/python: No module named pip`.
  - `python -c "import django; ..."` -> `ModuleNotFoundError: No module named 'django'`.
  - No existe `.venv/`, `venv/`, `pyvenv.cfg`, `pyenv`, `poetry`, `uv`, `pipenv` ni `conda` en todo el sistema (`find / -maxdepth 4` devolvió 0 binarios de Python/venv/package-managers).
  - En `/usr/lib/python3.14/site-packages/` solo hay paquetes base del sistema operativo (`pydantic`, `jinja2`, `orjson`, `defusedxml`, `psutil`, etc.); ninguna dependencia de `requirements.txt` (Django 6.0.2, DRF 3.16.1, SimpleJWT, psycopg2-binary, cloudinary, etc.) está instalada.
- **Node.js / Frontend**:
  - `node`, `npm`, `npx`, `yarn`, `pnpm`, `nvm.sh` completamente ausentes tanto en `PATH` como en `$HOME`, `/opt`, `/usr/local` y paquetes `pacman`.
  - `frontend_project/node_modules/` **no existe** (`ls: no se puede acceder a 'frontend_project/node_modules': No existe el fichero o el directorio`).
  - No existen archivos `.bashrc`, `.zshrc`, `.profile` ni directorio `~/.local` en `/home/patrick`.
- **Docker / Contenedores**: `docker` y `podman` ausentes en el sistema.
- **Linters / Typecheckers**: `pytest`, `ruff`, `flake8`, `black`, `mypy` ausentes. Tampoco existe configuración de linter en el repo (`pyproject.toml`, `pytest.ini`, `.flake8`, `eslint*`, etc.) ni scripts `lint`/`test`/`typecheck` en `frontend_project/package.json`.
- **Variables de entorno**: No existe archivo `.env` en la raíz del proyecto (solo `.env.example`).

### 2.2 Inventario de comprobaciones definidas en el repositorio
| Fuente | Comprobaciones / Scripts declarados |
|---|---|
| `AGENTS.md` | `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test autenticacion --noinput`, `python scripts/versionamiento.py check`, `cd frontend_project && npm ci && npm run build`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING` |
| `.github/workflows/deploy.yml` | `python scripts/versionamiento.py check`, `python -m unittest discover -s tests -p 'test_versionamiento.py'`, `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test autenticacion --noinput`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, `npm ci && npm run build` (con servicio `postgres:16-alpine` y `python-version: '3.12'`, `node-version: '24'`) |
| `.github/workflows/pr-lint.yml` | `python -m unittest discover -s tests -p 'test_versionamiento.py'`, `python scripts/versionamiento.py lint --before ... --after ...` |
| `build.sh` | `pip install -r requirements.txt`, `DATABASE_URL="${TEST_DATABASE_URL}" python manage.py test autenticacion --noinput`, `python manage.py makemigrations --check --dry-run`, `python manage.py check --deploy --tag security --fail-level WARNING`, `python manage.py collectstatic --no-input`, `python manage.py migrate --noinput` |
| `frontend_project/package.json` | Solo `"dev": "vite"`, `"build": "vite build"`, `"preview": "vite preview"`. Sin `test`, `lint` ni `typecheck`. |

---

## 3. Registro Completo de Ejecución de Comandos

| # | Comando exacto | Entorno | Código de salida | Resultado |
|---|---|---|---|---|
| 1 | `git status --short` | Git sistema | `0` | Limpio salvo `?? .agents/` |
| 2 | `python scripts/versionamiento.py check` | Python 3.14.9 stdlib | `0` | **PASS**: `Versión consistente: 5.28.1` |
| 3 | `python -m unittest discover -s tests -p 'test_versionamiento.py' -v` | Python 3.14.9 stdlib | `0` | **PASS**: 22 tests en 7.728s (`OK`) |
| 4 | `python -B -c "... ast.parse(...) ..."` (verificación sintáctica AST de los 84 `.py`) | Python 3.14.9 stdlib | `0` | **83 OK / 1 Error de codificación**: `temp_views_0891f6b.py` está en UTF-16 LE (`b'\xff\xfef\x00r...'`), 0 `SyntaxError` en los 83 archivos UTF-8 |
| 5 | `python manage.py check` | Python 3.14.9 (sin venv/Django) | `1` | **BLOCKED**: `ModuleNotFoundError: No module named 'django'` |
| 6 | `python manage.py makemigrations --check --dry-run` | Python 3.14.9 (sin venv/Django) | `1` | **BLOCKED**: `ModuleNotFoundError: No module named 'django'` |
| 7 | `python manage.py test autenticacion --noinput` | Python 3.14.9 (sin venv/Django) | `1` | **BLOCKED**: `ModuleNotFoundError: No module named 'django'` |
| 8 | `python manage.py test --noinput` | Python 3.14.9 (sin venv/Django) | `1` | **BLOCKED**: `ModuleNotFoundError: No module named 'django'` |
| 9 | `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING` | Python 3.14.9 (sin venv/Django) | `1` | **BLOCKED**: `ModuleNotFoundError: No module named 'django'` |
| 10 | `(cd frontend_project && npm run build)` | Bash (sin Node/npm) | `127` | **BLOCKED**: `bash: línea 1: npm: orden no encontrada` |
| 11 | `docker compose config` | Bash (sin Docker) | `127` | **BLOCKED**: `bash: línea 2: docker: orden no encontrada` |

### Salidas verbatim relevantes

**Comando 2 (`scripts/versionamiento.py check`)**:
```text
Versión consistente: 5.28.1
EXIT_CODE=0
```

**Comando 3 (`tests/test_versionamiento.py`)**:
```text
test_increment_resets_correct_segments (test_versionamiento.FormatTests.test_increment_resets_correct_segments) ... ok
test_malformed_or_incoherent_declarations_fail (test_versionamiento.FormatTests.test_malformed_or_incoherent_declarations_fail) ... ok
test_unversioned_and_bot_subjects_ignored (test_versionamiento.FormatTests.test_unversioned_and_bot_subjects_ignored) ... ok
test_valid_keywords_and_alias (test_versionamiento.FormatTests.test_valid_keywords_and_alias) ... ok
test_atomic_push_only_publishes_generated_tags (test_versionamiento.GitIntegrationTests.test_atomic_push_only_publishes_generated_tags) ... ok
test_batch_order_tags_sync_and_rerun (test_versionamiento.GitIntegrationTests.test_batch_order_tags_sync_and_rerun) ... ok
test_changelog_records_each_original_author_instead_of_version_bot (test_versionamiento.GitIntegrationTests.test_changelog_records_each_original_author_instead_of_version_bot) ... ok
test_changelog_records_github_actor_separately_from_git_author (test_versionamiento.GitIntegrationTests.test_changelog_records_github_actor_separately_from_git_author) ... ok
test_corrupt_version_fails_before_mutation (test_versionamiento.GitIntegrationTests.test_corrupt_version_fails_before_mutation) ... ok
test_dirty_checkout_and_feature_branch_rejected (test_versionamiento.GitIntegrationTests.test_dirty_checkout_and_feature_branch_rejected) ... ok
test_existing_tag_never_overwritten (test_versionamiento.GitIntegrationTests.test_existing_tag_never_overwritten) ... ok
test_initial_push_and_missing_version (test_versionamiento.GitIntegrationTests.test_initial_push_and_missing_version) ... ok
test_initial_release_starts_at_five_and_patch_is_idempotent (test_versionamiento.GitIntegrationTests.test_initial_release_starts_at_five_and_patch_is_idempotent) ... ok
test_initial_tag_is_not_created_for_invalid_batch (test_versionamiento.GitIntegrationTests.test_initial_tag_is_not_created_for_invalid_batch) ... ok
test_invalid_batch_does_not_partially_version (test_versionamiento.GitIntegrationTests.test_invalid_batch_does_not_partially_version) ... ok
test_local_versioning_does_not_invent_github_user (test_versionamiento.GitIntegrationTests.test_local_versioning_does_not_invent_github_user) ... ok
test_merge_commit_preserves_individual_versions (test_versionamiento.GitIntegrationTests.test_merge_commit_preserves_individual_versions) ... ok
test_non_fast_forward_range_fails (test_versionamiento.GitIntegrationTests.test_non_fast_forward_range_fails) ... ok
test_pr_lint_accepts_divergence_and_excludes_base_only_commits (test_versionamiento.GitIntegrationTests.test_pr_lint_accepts_divergence_and_excludes_base_only_commits) ... ok
test_pr_lint_rejects_unrelated_histories (test_versionamiento.GitIntegrationTests.test_pr_lint_rejects_unrelated_histories) ... ok
test_standard_batch_makes_no_commits (test_versionamiento.GitIntegrationTests.test_standard_batch_makes_no_commits) ... ok
test_subject_is_data_not_shell_code (test_versionamiento.GitIntegrationTests.test_subject_is_data_not_shell_code) ... ok

----------------------------------------------------------------------
Ran 22 tests in 7.728s

OK
EXIT_CODE=0
```

**Comandos 5–9 (`manage.py`)**:
```text
Traceback (most recent call last):
  File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 11, in main
    from django.core.management import execute_from_command_line
ModuleNotFoundError: No module named 'django'

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 22, in <module>
    main()
    ~~~~^^
  File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 13, in main
    raise ImportError(
    ...<3 lines>...
    ) from exc
ImportError: Couldn't import Django. Are you sure it's installed and available on your PYTHONPATH environment variable? Did you forget to activate a virtual environment?
EXIT_CODE=1
```

**Comandos 10–11 (`npm` y `docker`)**:
```text
bash: línea 1: npm: orden no encontrada
EXIT_CODE=127
bash: línea 2: docker: orden no encontrada
EXIT_CODE=127
```

---

## 4. Análisis Crítico de Cobertura y Calidad de la Suite de Pruebas

### 4.1 Inventario cuantitativo real
En todo el repositorio existen **únicamente 2 archivos de pruebas formales** (148 métodos `test_*` en total):

1. `autenticacion/tests.py` (1,385 líneas, **126 métodos `test_*`**):
   - `SecurityTests` (`TestCase`): **39 tests** (líneas 49–378)
   - `ConcurrencyTests` (`TransactionTestCase`): **5 tests** (líneas 382–468, todos con `@skipUnlessDBFeature('has_select_for_update')`)
   - `WompiTests` (`TestCase`): **18 tests** (líneas 475–670)
   - `EstandarPaquetesTests` (`TestCase`): **13 tests** (líneas 678–875)
   - `SeedActividadesTests` (`TransactionTestCase`): **2 tests** (líneas 878–911)
   - `RecorridosGpsTests` (`TestCase`): **27 tests** (líneas 914–1168)
   - `GrupoRecorridoTests` (`TestCase`): **10 tests** (líneas 1172–1266)
   - `ImagenesPerfilTests` (`TestCase`): **9 tests** (líneas 1269–1359)
   - `ReservarHoyCommandTests` (`TestCase`): **3 tests** (líneas 1362–1384)
2. `tests/test_versionamiento.py` (267 líneas, **22 métodos `test_*`**):
   - `FormatTests`: **4 tests**
   - `GitIntegrationTests`: **18 tests**
3. `frontend_project/`: **0 pruebas automatizadas** (sin Vitest, Jest, Playwright ni Cypress; `scratch/test_axios.js` no es una suite de pruebas).

### 4.2 Deficiencias estructurales detectadas en los tests y pipelines existentes

1. **Dependencia implícita de `DEBUG=true` en 46 tests de API (`autenticacion/tests.py`)**:
   - `amazoniaviva/settings.py:40,116` fija `DEBUG = config('DEBUG', default=False, cast=bool)` y `SECURE_SSL_REDIRECT = not DEBUG`.
   - `SecurityTests`, `ConcurrencyTests`, `WompiTests` y `EstandarPaquetesTests` declaran `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, ...)`, pero **`RecorridosGpsTests` (L914, 27 tests), `GrupoRecorridoTests` (L1172, 10 tests) e `ImagenesPerfilTests` (L1269, 9 tests) NO lo declaran**.
   - Consecuencia: si `python manage.py test autenticacion` corre con `DEBUG=false` (como ocurriría en un entorno configurado para producción o al invocar `build.sh` con un `.env` de producción), `SecurityMiddleware` devolvería `301 Moved Permanently` hacia `https://` en esas 46 pruebas. Solo pasan en `.github/workflows/deploy.yml:49` porque el CI fuerza `DEBUG: 'true'`.
2. **Pruebas de concurrencia inactivas en SQLite**:
   - Los 5 tests de `ConcurrencyTests` (`autenticacion/tests.py:405-467`) usan `@skipUnlessDBFeature('has_select_for_update')`. En cualquier ejecución local con SQLite se saltan silenciosamente; solo ejercen bloqueo real en PostgreSQL.
3. **Integraciones externas totalmente simuladas (`mock`)**:
   - `WompiTests` (18 tests) parchea `autenticacion.wompi.consultar_transaccion` y `requests.get`. No existe prueba de contrato/sandbox ni verificación del flujo de redirección del cliente en `frontend_project/src/views/pago.vue`.
   - `ImagenesPerfilTests` (9 tests) parchea `cloudinary.uploader.upload_resource` y `cloudinary.uploader.destroy` y envía `b'x' * 100` como `foto.png`, por lo que no prueba validación real de cabeceras de imagen/Pillow ni subida real.
4. **Riesgo de build/reproducibilidad en frontend (`frontend_project/package.json` y `Dockerfile`)**:
   - `frontend_project/package.json:25` declara `"vite": "beta"` (rango móvil no fijado).
   - `frontend_project/Dockerfile:6` ejecuta `RUN npm install` en lugar de `npm ci` (a diferencia de `.github/workflows/deploy.yml:106` y `AGENTS.md:38`), lo que permite divergencias respecto a `package-lock.json` al construir la imagen Docker.
   - No hay `npm run lint`, `vue-tsc` ni tests unitarios/E2E en el frontend.
5. **Contradicción de entorno y archivos heredados en el repositorio**:
   - `requirements.txt` y `.github/workflows/deploy.yml` usan Python 3.12 (`amazoniaviva/Dockerfile:1`), mientras el host local tiene Python 3.14.9 sin dependencias instaladas.
   - El repositorio versiona archivos residuales y scripts de prueba ad-hoc en raíz y `scratch/`: `db.sqlite3`, `temp_views_0891f6b.py` (codificado en UTF-16 LE), `create_test_products.py`, `create_test_users.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `scratch/*`.

### 4.3 Brechas críticas de cobertura por dominio (`autenticacion/urls.py` y comandos)

Al cruzar las **73 rutas** de `autenticacion/urls.py` contra `autenticacion/tests.py`, **26 rutas (35.6%) no tienen ninguna referencia** en la suite, y varias de las 47 restantes solo tienen aserciones negativas (`403`/`400`/`404`) sin probar su flujo feliz ni reglas de negocio/IDOR:

| Área crítica | Qué falta por probar (brecha verificada) | Riesgo en producción |
|---|---|---|
| **Autenticación y registro multi-rol** | `/api/login/` solo se prueba en fallo (`401` y `429` en L143-144); **0 tests de login exitoso**, JWT claims, `/api/signup/agencia/`, `/api/signup/proveedor/`, `/api/verificaremail/`, `/api/verificar-credenciales/`. | Regresiones en onboarding de empresas/proveedores, emisión de tokens o verificación de correo sin detección automática. |
| **Logística de agencias y salidas** | **0 tests** en `/api/agencia/gestion-logistica/`, `/anular/`, `/anular-salida/`, `/exportar/`, y `/api/mis-reservas/<pk>/cancelar/`. | Anulación masiva de salidas, liberación de cupos, estados de detalles y exportación de manifiestos sin cobertura ni verificación de IDOR. |
| **Postventa de productos (turista y proveedor)** | **0 tests** en `/api/mis-productos/`, `/api/mis-productos/devolucion/`, `/api/mis-productos/cancelar/`, `/api/proveedor/gestion-logistica/actualizar-estado/`, `/exportar-global/`. Además `/api/proveedor/gestion-logistica/` y `/exportar/` solo tienen test `403` (L72). | Cambios de estado de envío, devoluciones, cancelaciones del turista y reportes mensuales pueden fallar o quedar expuestos a acceso cruzado. |
| **Experiencias, evidencias y ZIP** | `/api/experiencias/dashboard/` y `/zip/` solo tienen test `403`; `/evidencia/` solo `403`; `/api/turista/experiencias/` tiene **0 tests**. | Subida real de archivos de evidencia, generación de archivos ZIP y reglas de propiedad en flujo feliz sin validar. |
| **Liquidación y retiros (vistas HTTP)** | `/api/liquidacion/retiros/`, `/movimientos/`, `/exportar/` tienen **0 tests**; `/saldos/` solo tiene `403` (L72). `cambiar_estado()` se prueba directo en Python, no por endpoint/comando `cambiar_estado_retiro`. | Exposición de datos financieros de terceros (IDOR) o errores en reportes/paginación de movimientos sin cobertura HTTP. |
| **Cargas masivas Excel** | **0 tests** en `/api/pack/carga-masiva/` y `/api/productos/carga-masiva/`. | Riesgos de parsing malformado, inyección de fórmulas Excel/CSV, timeouts o corrupción parcial de catálogos. |
| **Catálogos, favoritos, cupos y perfil público** | **0 tests** en `/api/favoritos/`, `/api/cupos/<pk>/`, `/api/perfil/publico/<id>/`, `/api/user/stats/`, `/api/dashboard/stats/`. | Errores de disponibilidad de cupos o fuga de información en perfiles/estadísticas. |
| **Comandos operativos** | **12 de 18** comandos en `autenticacion/management/commands/` sin tests, incluido el crítico **`expirar_pedidos`** (liberación automática de inventario/cupos de órdenes pendientes), `auditar_operaciones`, `cambiar_estado_retiro`, `invalidar_sesiones`. | Órdenes vencidas que retienen stock/cupos indefinidamente o comandos operativos que fallen en producción. |
| **Frontend completo (Vue 3 / Vite)** | **0 tests** unitarios, de integración o E2E (carrito, checkout Wompi, formularios, rutas protegidas por rol, modo offline de recorridos). | Todo el flujo de cliente real en navegador carece de regresión automatizada. |

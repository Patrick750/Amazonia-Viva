# Progress — explorer_backend_gen2_r3

Last visited: 2026-11-20T21:00:00Z

## Estado actual
- [x] Lectura inicial (`ORIGINAL_REQUEST.md`, `DISPATCH.md`) y creación de `BRIEFING.md`
- [x] Bloque 1: Configuración del servidor y Postgres (`amazoniaviva/*`, `docker-compose.yml`, `.env.example`, `build.sh`, `.github/workflows/deploy.yml`)
- [x] Bloque 2: Modelos y constraints (`autenticacion/models.py`)
- [x] Bloque 3: Migraciones (`autenticacion/migrations/*`)
- [x] Bloque 4: Comandos de administración y scripts raíz (`management/commands/*`, raíz)
- [x] Bloque 5: Lógica crítica transaccional, pagos, pedidos, retiros (`compras.py`, `operaciones_pedidos.py`, `retiros.py`, `wompi.py`, `vistas_pagos.py`, `vistas_liquidacion.py`)
- [x] Bloque 6: Vistas, serializers, permisos, módulos auxiliares, stubs y residuales
- [x] Handoff final (`handoff.md`) y notificación al orquestador

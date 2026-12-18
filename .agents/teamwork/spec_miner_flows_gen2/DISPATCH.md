# Dispatch Assignment — spec_miner_flows_gen2

- **Role**: Requirements, API Contracts & Core User Flows Spec Miner
- **Working directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/`
- **Workspace root**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- **Authoritative request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Constraint**: SOLO LECTURA sobre el repositorio. NO modifiques, crees ni elimines archivos del proyecto fuera de tu directorio de trabajo en `.agents/teamwork/spec_miner_flows_gen2/`.


## 2026-11-20T19:54:22Z

Objetivo:
Mapear y contrastar las especificaciones/documentación del proyecto frente a los flujos principales de usuario implementados de extremo a extremo, evaluando si cubren lo necesario para operar con clientes reales:
1. Inventariar todo lo documentado en `documentacion/`, `README*`, `AGENTS.md`, `VERSION`, `urls.py` y `router` del frontend.
2. Reconstruir cada flujo principal de usuario punta a punta (UI -> llamada API -> backend view/serializer -> modelo/BD -> respuesta/efecto en UI), por ejemplo: autenticación/registro/sesión/perfil, recuperación de contraseña, gestión o consulta de catálogos/paquetes/reservas/pagos/roles administrativos (según lo que exista en el proyecto).
3. Detectar desalineaciones entre documentación, backend y frontend (endpoints que el frontend llama y no existen o viceversa, campos distintos, flujos truncados, funcionalidades prometidas en docs/UI pero sin implementación real, o flujos esenciales para clientes reales ausentes como confirmación, pagos reales, cancelación, privacidad/términos, recuperación de acceso, errores de red).

Entregables: `progress.md`, `flows_inventory.md`, `handoff.md`.

## 2026-11-20T20:39:58Z
**Context**: Verificación de estado (heartbeat / safety timer) en spec_miner_flows_gen2.
**Content**: Llevamos ~35 min desde tu despacho y tu `progress.md` no se ha actualizado desde las 15:05-05:00 (20:05Z). Por favor confirma tu estado actual, actualiza `progress.md` y prioriza consolidar `flows_inventory.md` y `handoff.md` de forma incremental.
**Action**: Responde con tu estado y avanza a la redacción de `flows_inventory.md` y `handoff.md`.

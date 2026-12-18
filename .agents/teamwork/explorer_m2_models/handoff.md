# Handoff Report: `explorer_m2_models` (`M2_data_detalles_venta`: `P0-08` + `P1-07`)

**Summary**: `Detalles_Venta.producto` and `Detalles_Venta.paquete` are currently `IntegerField(null=False)` columns literally named `producto` and `paquete` in `autenticacion_detalles_venta` (referenced by 7 raw SQL queries in `autenticacion/views.py`). Keeping `db_column='producto'` / `db_column='paquete'` on nullable `ForeignKey(..., on_delete=models.PROTECT, null=True, blank=True)` with a 3-step `0020` migration (nullable `IntegerField` → `RunPython` cleanup/deduplication → `ForeignKey` + `AddIndex` + `AddConstraint`) and updating all `0`-sentinel / `__gt=0` / raw-ID call sites across `autenticacion/` resolves `P0-08` and `P1-07` safely for both SQLite and PostgreSQL in Django 6.0.2.

---

## 1. Observation

### 1.1 Current `Detalles_Venta` Schema & Migration History (`0001`..`0019`)
- `autenticacion/models.py:453-458`:
  ```python
  venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles_venta')
  producto = models.IntegerField(null=False, blank=False)
  paquete = models.IntegerField(null=False, blank=False)
  cantidad = models.IntegerField(null=False, blank=False)
  precio_unitario = models.DecimalField(max_digits=12, decimal_places=2, null=False, blank=False)
  estado = models.CharField(max_length=40, default='Pendiente de Empaque', verbose_name="Estado del Item")
  ```
- `autenticacion/migrations/0001_initial.py:263-271`: Creates `Detalles_Venta` with `('producto', models.IntegerField())` and `('paquete', models.IntegerField())`.
- `autenticacion/migrations/0007_detalles_venta_estado.py:13-17`: Adds `estado`. No other migration (`0002`..`0019`) alters `Detalles_Venta`.
- **Verified DB column names**: In `autenticacion_detalles_venta`, the columns are literally named `producto` and `paquete` (`integer NOT NULL`), **NOT** `producto_id` or `paquete_id`.

### 1.2 All Code Sites Dependent on `Detalles_Venta.producto` / `.paquete` Being `IntegerField` (with `0` Sentinel)
1. **Raw SQL queries referencing column names `dv.producto` and `dv.paquete` directly**:
   - `autenticacion/views.py:267, 275` (`PaquetesTuristicos`)
   - `autenticacion/views.py:647, 648, 655` (`CatalogoTours`)
   - `autenticacion/views.py:800, 801` (`CatalogoProductos`)
2. **ORM writes passing integer PKs and `0` sentinels**:
   - `autenticacion/compras.py:101-102`: `producto=obj.pk if producto else 0, paquete=0 if producto else obj.pk`
   - `autenticacion/management/commands/seed_ventas.py:64-66, 101-103`
   - `autenticacion/management/commands/seed_compras_agencias.py:67-69`
   - `autenticacion/tests.py:58, 435, 949, 1190`
3. **ORM filters using `__gt=0` (unsupported on `ForeignKey`)**:
   - `autenticacion/operaciones_pedidos.py:11, 44`: `producto__gt=0`, `paquete__gt=0`
   - `autenticacion/views.py:1637` (`MisReservasView`): `paquete__gt=0`
   - `autenticacion/views.py:2211` (`MisProductosTuristaView`): `producto__gt=0`
   - `autenticacion/vistas_experiencias.py:227, 239` (`MisExperienciasTuristaView`): `paquete__gt=0`
4. **ORM attributes / comparisons / dict keys expecting `int` instead of model instance**:
   - `autenticacion/compras.py:120-126`: `det.producto` / `det.paquete` passed to `.get(pk=...)` (works with `_id` without extra query).
   - `autenticacion/operaciones_pedidos.py:12, 19, 45`: `pk=inicial.producto`, `pk=detalle.producto`, `pk=inicial.paquete`.
   - `autenticacion/wompi.py:124-125, 153`: `[d.producto for d in detalles]` / `[d.paquete for d in detalles]` and `if detalle.producto`.
   - `autenticacion/views.py:1643, 1683` (`MisReservasView`): `paquetes_map.get(detalle.paquete)` (would return `None` if `detalle.paquete` is a `PaqueteTuristico` instance!).
   - `autenticacion/views.py:1825, 1969-1970` (`GestionLogisticaAgenciaAPIView`): `detalles_dict[(det.venta_id, det.paquete)]`, `p['id'] == dc.paquete`, `paquete__id=dc.paquete`.
   - `autenticacion/views.py:2039` (`GestionLogisticaProveedorAPIView`): `prod_id = vp.producto`, `p.id == prod_id`.
   - `autenticacion/views.py:2219, 2241, 2242, 2255` (`MisProductosTuristaView`): `prods_map.get(det.producto)`, `'producto_id': det.producto`.
   - `autenticacion/vistas_experiencias.py:35, 49, 53, 55, 57, 58, 121, 151, 178-181, 231, 246, 250, 287`: notably lines 178-181 `if detalle.paquete and detalle.paquete > 0:` (would raise `TypeError` on `PaqueteTuristico > int`!).
   - `autenticacion/vistas_reportes.py:134, 146, 151, 175` (`ExportarDespachoProveedorAPIView`): already expects `ForeignKey` (`producto__proveedor_id`, `.select_related(..., 'producto')`, `det.producto.nombre`) — currently crashes with `FieldError` (HTTP 500)!
   - `autenticacion/vistas_reportes.py:269` (`ExportarVentasGlobalesMensualAPIView`): `prod_map.get(det.producto, f'Prod#{det.producto}')`.
   - `autenticacion/management/commands/auditar_operaciones.py:16`: `if d.paquete` (triggers extra query per row unless `d.paquete_id`).

### 1.3 Existing Constraints, Numeric Fields & `on_delete` Policies in `autenticacion/models.py`
- `requirements.txt:9`: `Django==6.0.2`. (Note: local `/usr/bin/python3` is Python 3.14.9 without `django` installed in system site-packages; verified Django 6.0 `UniqueConstraint` syntax in existing `0018_recorridos_gps.py:48`, `0019_ubicacion_compartida.py:28`, and Django 6.0 `CheckConstraint(condition=...)` via documentation).
- Existing numeric/monetary fields without DB `CheckConstraint`s:
  - `PaqueteTuristico` (`models.py:251, 253`): `precio` (`DecimalField(10, 2)`), `capacidad` (`PositiveIntegerField` — note: no `cupo` field exists; it is `capacidad`).
  - `Productos` (`models.py:383, 384`): `stock` (`IntegerField`), `precio` (`DecimalField(12, 2)`).
  - `Items` (`models.py:407, 408`): `cantidad` (`PositiveIntegerField`), `precio` (`DecimalField(12, 2)`).
  - `Venta` (`models.py:425-426, 429`): `total` (`DecimalField(12, 2)`). Already has `Meta.constraints = [models.UniqueConstraint(fields=['usuario', 'clave_operacion'], name='venta_operacion_unica')]`.
  - `Detalles_Venta` (`models.py:456, 457`): `cantidad` (`IntegerField`), `precio_unitario` (`DecimalField(12, 2)`). (Note: no `subtotal` column exists on `Detalles_Venta`).
  - `ReservaFecha` (`models.py:477`): `cantidad` (`PositiveIntegerField`).
  - `ExperienciaCalificacion` (`models.py:496, 497`): `detalle_venta` (`ForeignKey`, **no** `unique_together` or `OneToOneField`), `puntuacion` (`PositiveSmallIntegerField`).
  - `SolicitudRetiro` (`models.py:507`): `monto` (`DecimalField(12, 2)`).
- `Favoritos` (`models.py:411-415`): `usuario` (`FK`), `producto` (`FK, null=True, blank=True`), `paquetes` (`FK, null=True, blank=True`). No `unique_together` or `UniqueConstraint` exists in `0001_initial.py:243-250`.
- `on_delete` conflicts:
  - `Venta.usuario` (`models.py:430`): `on_delete=models.CASCADE` vs `EventoPago.venta` (`models.py:538`): `on_delete=models.PROTECT`.
  - `SolicitudRetiro.usuario` (`models.py:506`): `on_delete=models.CASCADE` vs `CambioEstadoRetiro.solicitud` (`models.py:530`): `on_delete=models.PROTECT`.
  - `Productos.categorias` (`386`), `Productos.proveedor` (`387`), `PaqueteTuristico.agencia` (`276`): `on_delete=models.CASCADE`.

---

## 2. Logic Chain

### 2.1 `Detalles_Venta` ForeignKey & Column Strategy (`db_column='producto'` / `db_column='paquete'`)
1. Because `autenticacion_detalles_venta` already has columns named `producto` and `paquete` (not `producto_id`/`paquete_id`) AND 7 raw SQL queries in `views.py` (`267, 275, 647, 648, 655, 800, 801`) directly query `dv.producto = p.id` and `dv.paquete = p.id`, using `db_column='producto'` and `db_column='paquete'` on the new `ForeignKey` fields:
   - Keeps the physical DB column names `producto` and `paquete` unchanged (zero `RENAME COLUMN` risk, 100% raw SQL compatibility).
   - Gives full Django ORM `ForeignKey` semantics (`det.producto`, `det.producto_id`, `select_related('producto')`, `producto__proveedor_id=...`, `values('paquete')`, automatic B-Tree indexes).
2. `Productos.id` and `PaqueteTuristico.id` are `BigAutoField` (`bigint` in PostgreSQL), whereas `Detalles_Venta.producto` and `.paquete` are currently `IntegerField` (`integer`/`int4`). Changing `IntegerField` → `ForeignKey` automatically widens the column to `bigint` (`int8`) and adds the FK constraint + index.
3. Because existing rows in `autenticacion_detalles_venta` store `0` in the unused column (`producto=0` for packages, `paquete=0` for products) and may contain orphaned IDs from prior deletions, adding a `ForeignKey` directly onto `IntegerField(null=False)` would fail with `IntegrityError` when PostgreSQL/SQLite validates the new FK constraint.
4. Therefore, migration `0020` **must** execute in 3 distinct phases:
   - **Phase 1**: `AlterField` `producto` and `paquete` to `IntegerField(null=True, blank=True)` (drops `NOT NULL` so `NULL` is permitted).
   - **Phase 2**: `RunPython` cleans data: sets `<= 0` and any IDs not existing in `Productos`/`PaqueteTuristico` to `None` (`NULL`), deduplicates `Favoritos` & `ExperienciaCalificacion`, and sanitizes any invalid `Items` rows.
   - **Phase 3**: `AlterField` `producto` and `paquete` to `ForeignKey(..., null=True, blank=True, db_column=..., on_delete=models.PROTECT, related_name='detalles_venta')`.

### 2.2 Django 6.0.2 Constraints & Uniqueness Semantics
1. In Django 6.0.2, `CheckConstraint(check=...)` was removed (`RemovedInDjango60Warning`); `condition=models.Q(...)` is mandatory.
2. In `Favoritos`, a single `UniqueConstraint(fields=['usuario', 'producto', 'paquetes'])` would **fail to prevent duplicates** in both PostgreSQL and SQLite because SQL treats `NULL != NULL` (`(1, 5, NULL)` could be inserted infinitely many times). Two **partial** `UniqueConstraint`s (`condition=models.Q(producto__isnull=False)` and `condition=models.Q(paquetes__isnull=False)`) plus an XOR `CheckConstraint` enforce true uniqueness on both PostgreSQL and SQLite 3.8+.
3. In `ExperienciaCalificacion`, `vistas_experiencias.py:85, 149, 254` calls `det.calificacion.first()`. Changing `detalle_venta` to `OneToOneField` would break `.first()` with `AttributeError`. Keeping `ForeignKey(..., related_name='calificacion')` and adding `UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle')` preserves `.first()` while preventing duplicate ratings and `MultipleObjectsReturned` in `update_or_create`.
4. For `Detalles_Venta` mutual exclusivity, `~(models.Q(producto__isnull=False) & models.Q(paquete__isnull=False))` prevents any row from referencing both a product and a package, while **not** crashing `0020` on `AddConstraint` if a historical database contained an orphaned ID that Phase 2 nulled out (making both `NULL`). New writes in `compras.py` always populate exactly one FK.
5. All constraint and index names must stay `<= 63` characters for PostgreSQL identifier limits (all designed names are `<= 39` characters).

### 2.3 `on_delete` Policies
1. `Venta.usuario` and `SolicitudRetiro.usuario` currently use `CASCADE`, which conflicts with `PROTECT` on `EventoPago.venta` and `CambioEstadoRetiro.solicitud`: deleting a user either fails unpredictably with `ProtectedError` or silently destroys financial/accounting records. Changing both to `on_delete=models.PROTECT` (keeping `null=False`) makes financial history immutable; users with history are deactivated (`is_active=False`), not hard-deleted.
2. `Detalles_Venta.producto` and `Detalles_Venta.paquete` should use `on_delete=models.PROTECT, null=True, blank=True` (not `SET_NULL`). If `SET_NULL` were used, deleting a sold `Productos`/`PaqueteTuristico` would orphan financial line items, break `vistas_liquidacion.py` attribution, and leave `(NULL, NULL)` rows. With `PROTECT`, sold catalog items cannot be hard-deleted (enforcing the soft-delete pattern `disponible=False`/`activo=False` tested in `tests.py:108`).
3. Changing `Productos.categorias`, `Productos.proveedor`, and `PaqueteTuristico.agencia` to `on_delete=models.PROTECT` prevents accidental cascade deletion (such as `seed_categorias_productos.py` or admin deletes) and emits zero SQL DDL changes (Django enforces `on_delete` in Python).

---

## 3. Caveats

1. **Local Python runtime lacks Django**: `/usr/bin/python3` (`Python 3.14.9`) does not have `django` installed (`ModuleNotFoundError: No module named 'django'`), so `makemigrations --check` and `migrate` could not be executed in this workspace. All migration operations were verified by static inspection of migrations `0001`..`0019` and Django 6.0 documentation.
2. **Mandatory companion code updates**: Converting `Detalles_Venta.producto`/`paquete` from `IntegerField` (`0` sentinel) to `ForeignKey(null=True)` **requires** updating all 13 call sites listed in Section 1.2 (especially `compras.py:101-102`, `operaciones_pedidos.py:11,44`, `wompi.py:124-125,153`, `views.py:1637,1643,1683,1825,1969-1970,2039,2211,2219,2241,2255`, `vistas_experiencias.py`, `vistas_reportes.py:269`, `seed_ventas.py`, `seed_compras_agencias.py`, `tests.py`) in the same M2 PR, or existing views and tests will raise `ValueError`/`TypeError`/`FieldError`.
3. **Out-of-scope M2 items noted for completeness**: `M2_data_detalles_venta` in `PROJECT.md` also includes `DATABASES` pooling/timeouts in `amazoniaviva/settings.py:171-180` and XML escaping in `ExportarManifiestoBase._export_pdf` (`autenticacion/vistas_reportes.py:415,425,430`). Legacy schema anomalies (`Usuario.group`, `Agencia.logitud`, `Proveedor.logitid`) are intentionally untouched to avoid breaking unrelated code.
4. **Existing dirty-data risk on `AddConstraint`**: If a target DB already has `Productos(stock < 0)`, `PaqueteTuristico(capacidad = 0)`, or `SolicitudRetiro(monto <= 0)`, `AddConstraint` will fail unless audited/fixed beforehand (`python manage.py auditar_operaciones`). In `0020`, `Items`, `Favoritos`, `ExperienciaCalificacion`, and `Detalles_Venta` are explicitly sanitized in `RunPython`. Also note `FavoritoView.post` (`views.py:870-900`) should reject requests sending both `producto` and `paquetes` or nonexistent IDs so it returns HTTP 400 instead of 500 `IntegrityError`.

---

## 4. Conclusion

### 4.1 Exact Field & `Meta` Changes for `autenticacion/models.py`

1. **`PaqueteTuristico`**:
   - `agencia`: `on_delete=models.PROTECT` (from `CASCADE`)
   - `Meta.constraints`:
     - `models.CheckConstraint(condition=models.Q(precio__gte=0), name='paqueteturistico_precio_no_negativo')`
     - `models.CheckConstraint(condition=models.Q(capacidad__gt=0), name='paqueteturistico_capacidad_positiva')`
   - `Meta.indexes`:
     - `models.Index(fields=['activo', 'tipo_paquete'], name='idx_paquete_activo_tipo')`

2. **`Productos`**:
   - `categorias`: `on_delete=models.PROTECT` (from `CASCADE`)
   - `proveedor`: `on_delete=models.PROTECT` (from `CASCADE`)
   - `class Meta`:
     - `constraints`:
       - `models.CheckConstraint(condition=models.Q(stock__gte=0), name='productos_stock_no_negativo')`
       - `models.CheckConstraint(condition=models.Q(precio__gte=0), name='productos_precio_no_negativo')`
     - `indexes`:
       - `models.Index(fields=['disponible', 'tipo_catalogo'], name='idx_productos_disp_catalogo')`

3. **`Items`**:
   - `class Meta`:
     - `constraints`:
       - `models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='items_cantidad_positiva')`
       - `models.CheckConstraint(condition=models.Q(precio__gte=0), name='items_precio_no_negativo')`
       - `models.CheckConstraint(condition=(models.Q(producto__isnull=False, paquetes__isnull=True) | models.Q(producto__isnull=True, paquetes__isnull=False)), name='items_producto_o_paquete_exclusivo')`

4. **`Favoritos`**:
   - `class Meta`:
     - `constraints`:
       - `models.UniqueConstraint(fields=['usuario', 'producto'], condition=models.Q(producto__isnull=False), name='favorito_unico_usuario_producto')`
       - `models.UniqueConstraint(fields=['usuario', 'paquetes'], condition=models.Q(paquetes__isnull=False), name='favorito_unico_usuario_paquete')`
       - `models.CheckConstraint(condition=(models.Q(producto__isnull=False, paquetes__isnull=True) | models.Q(producto__isnull=True, paquetes__isnull=False)), name='favorito_producto_o_paquete_exclusivo')`

5. **`Venta`**:
   - `usuario`: `on_delete=models.PROTECT` (from `CASCADE`)
   - `class Meta` (preserving `venta_operacion_unica`):
     - `constraints`:
       - `models.UniqueConstraint(fields=['usuario', 'clave_operacion'], name='venta_operacion_unica')`
       - `models.CheckConstraint(condition=models.Q(total__gte=0), name='venta_total_no_negativo')`
     - `indexes`:
       - `models.Index(fields=['estado_pago', 'vence_en'], name='idx_venta_estado_pago_vence')`
       - `models.Index(fields=['usuario', 'fecha'], name='idx_venta_usuario_fecha')`
       - `models.Index(fields=['estado', 'estado_pago'], name='idx_venta_estado_pago')`

6. **`Detalles_Venta`**:
   - `producto = models.ForeignKey(Productos, on_delete=models.PROTECT, null=True, blank=True, db_column='producto', related_name='detalles_venta')`
   - `paquete = models.ForeignKey(PaqueteTuristico, on_delete=models.PROTECT, null=True, blank=True, db_column='paquete', related_name='detalles_venta')`
   - `class Meta`:
     - `constraints`:
       - `models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='detalles_venta_cantidad_positiva')`
       - `models.CheckConstraint(condition=models.Q(precio_unitario__gte=0), name='detalles_venta_precio_no_negativo')`
       - `models.CheckConstraint(condition=~(models.Q(producto__isnull=False) & models.Q(paquete__isnull=False)), name='detalles_venta_un_solo_tipo')`
     - `indexes`:
       - `models.Index(fields=['estado'], name='idx_detalles_venta_estado')`
       - `models.Index(fields=['producto', 'estado'], name='idx_detalles_prod_estado')`
       - `models.Index(fields=['paquete', 'estado'], name='idx_detalles_paq_estado')`

7. **`ReservaFecha`**:
   - `Meta.constraints`:
     - `models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='reservafecha_cantidad_positiva')`
   - `Meta.indexes`:
     - `models.Index(fields=['paquete', 'fecha'], name='idx_reservafecha_paq_fecha')`

8. **`ExperienciaCalificacion`**:
   - Keep `detalle_venta = models.ForeignKey(Detalles_Venta, on_delete=models.CASCADE, related_name='calificacion')`
   - `Meta.constraints`:
     - `models.UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle')`
     - `models.CheckConstraint(condition=models.Q(puntuacion__gte=1, puntuacion__lte=5), name='exp_calificacion_puntuacion_1_5')`

9. **`SolicitudRetiro`**:
   - `usuario`: `on_delete=models.PROTECT` (from `CASCADE`)
   - `Meta.constraints`:
     - `models.CheckConstraint(condition=models.Q(monto__gt=0), name='solicitud_retiro_monto_positivo')`
   - `Meta.indexes`:
     - `models.Index(fields=['usuario', 'estado'], name='idx_retiro_usuario_estado')`
     - `models.Index(fields=['fecha_solicitud'], name='idx_retiro_fecha')`

### 4.2 Complete `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py` Design

```python
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def limpiar_datos_previos(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    Detalles_Venta = apps.get_model('autenticacion', 'Detalles_Venta')
    Productos = apps.get_model('autenticacion', 'Productos')
    PaqueteTuristico = apps.get_model('autenticacion', 'PaqueteTuristico')
    Favoritos = apps.get_model('autenticacion', 'Favoritos')
    ExperienciaCalificacion = apps.get_model('autenticacion', 'ExperienciaCalificacion')
    Items = apps.get_model('autenticacion', 'Items')

    # 1. Convertir centinelas <= 0 y referencias huérfanas a NULL en Detalles_Venta
    Detalles_Venta.objects.using(db_alias).filter(producto__lte=0).update(producto=None)
    Detalles_Venta.objects.using(db_alias).filter(paquete__lte=0).update(paquete=None)

    productos_validos = Productos.objects.using(db_alias).values_list('pk', flat=True)
    Detalles_Venta.objects.using(db_alias).filter(producto__isnull=False).exclude(
        producto__in=productos_validos
    ).update(producto=None)

    paquetes_validos = PaqueteTuristico.objects.using(db_alias).values_list('pk', flat=True)
    Detalles_Venta.objects.using(db_alias).filter(paquete__isnull=False).exclude(
        paquete__in=paquetes_validos
    ).update(paquete=None)

    # 2. Limpiar Items inválidos (sin ambos FK o con ambos FK, o cantidad <= 0)
    Items.objects.using(db_alias).filter(
        models.Q(producto__isnull=True, paquetes__isnull=True)
        | models.Q(producto__isnull=False, paquetes__isnull=False)
    ).delete()
    Items.objects.using(db_alias).filter(cantidad__lte=0).update(cantidad=1)

    # 3. Normalizar y deduplicar Favoritos
    Favoritos.objects.using(db_alias).filter(
        producto__isnull=True, paquetes__isnull=True
    ).delete()
    for fav in Favoritos.objects.using(db_alias).filter(
        producto__isnull=False, paquetes__isnull=False
    ):
        Favoritos.objects.using(db_alias).get_or_create(
            usuario_id=fav.usuario_id, producto_id=fav.producto_id, paquetes_id=None
        )
        Favoritos.objects.using(db_alias).get_or_create(
            usuario_id=fav.usuario_id, producto_id=None, paquetes_id=fav.paquetes_id
        )
        fav.delete()

    keep_prod = (
        Favoritos.objects.using(db_alias)
        .filter(producto__isnull=False)
        .values('usuario_id', 'producto_id')
        .annotate(min_id=models.Min('id'))
        .values_list('min_id', flat=True)
    )
    Favoritos.objects.using(db_alias).filter(producto__isnull=False).exclude(
        id__in=list(keep_prod)
    ).delete()

    keep_paq = (
        Favoritos.objects.using(db_alias)
        .filter(paquetes__isnull=False)
        .values('usuario_id', 'paquetes_id')
        .annotate(min_id=models.Min('id'))
        .values_list('min_id', flat=True)
    )
    Favoritos.objects.using(db_alias).filter(paquetes__isnull=False).exclude(
        id__in=list(keep_paq)
    ).delete()

    # 4. Deduplicar ExperienciaCalificacion por detalle_venta (conservar la más reciente)
    keep_calif = (
        ExperienciaCalificacion.objects.using(db_alias)
        .values('detalle_venta_id')
        .annotate(max_id=models.Max('id'))
        .values_list('max_id', flat=True)
    )
    ExperienciaCalificacion.objects.using(db_alias).exclude(
        id__in=list(keep_calif)
    ).delete()


def revertir_nulos_detalles(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    Detalles_Venta = apps.get_model('autenticacion', 'Detalles_Venta')
    Detalles_Venta.objects.using(db_alias).filter(producto__isnull=True).update(producto=0)
    Detalles_Venta.objects.using(db_alias).filter(paquete__isnull=True).update(paquete=0)


class Migration(migrations.Migration):

    dependencies = [
        ('autenticacion', '0019_ubicacion_compartida'),
    ]

    operations = [
        # Fase 1: Permitir NULL en columnas enteras existentes
        migrations.AlterField(
            model_name='detalles_venta',
            name='producto',
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='detalles_venta',
            name='paquete',
            field=models.IntegerField(blank=True, null=True),
        ),
        # Fase 2: Limpieza y deduplicación de datos
        migrations.RunPython(limpiar_datos_previos, revertir_nulos_detalles),
        # Fase 3: Conversión a ForeignKey preservando nombres de columna en BD
        migrations.AlterField(
            model_name='detalles_venta',
            name='producto',
            field=models.ForeignKey(
                blank=True,
                db_column='producto',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='detalles_venta',
                to='autenticacion.productos',
            ),
        ),
        migrations.AlterField(
            model_name='detalles_venta',
            name='paquete',
            field=models.ForeignKey(
                blank=True,
                db_column='paquete',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='detalles_venta',
                to='autenticacion.paqueteturistico',
            ),
        ),
        # Fase 4: Políticas seguras on_delete=PROTECT
        migrations.AlterField(
            model_name='venta',
            name='usuario',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='venta_usuario',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            model_name='solicitudretiro',
            name='usuario',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='retiros',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            model_name='paqueteturistico',
            name='agencia',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='paquetes_agencia',
                to='autenticacion.agencia',
                verbose_name='Agencia',
            ),
        ),
        migrations.AlterField(
            model_name='productos',
            name='categorias',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='producto_categorias',
                to='autenticacion.categorias',
            ),
        ),
        migrations.AlterField(
            model_name='productos',
            name='proveedor',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='producto_proveedor',
                to='autenticacion.proveedor',
            ),
        ),
        # Fase 5: Índices
        migrations.AddIndex(
            model_name='productos',
            index=models.Index(fields=['disponible', 'tipo_catalogo'], name='idx_productos_disp_catalogo'),
        ),
        migrations.AddIndex(
            model_name='paqueteturistico',
            index=models.Index(fields=['activo', 'tipo_paquete'], name='idx_paquete_activo_tipo'),
        ),
        migrations.AddIndex(
            model_name='venta',
            index=models.Index(fields=['estado_pago', 'vence_en'], name='idx_venta_estado_pago_vence'),
        ),
        migrations.AddIndex(
            model_name='venta',
            index=models.Index(fields=['usuario', 'fecha'], name='idx_venta_usuario_fecha'),
        ),
        migrations.AddIndex(
            model_name='venta',
            index=models.Index(fields=['estado', 'estado_pago'], name='idx_venta_estado_pago'),
        ),
        migrations.AddIndex(
            model_name='detalles_venta',
            index=models.Index(fields=['estado'], name='idx_detalles_venta_estado'),
        ),
        migrations.AddIndex(
            model_name='detalles_venta',
            index=models.Index(fields=['producto', 'estado'], name='idx_detalles_prod_estado'),
        ),
        migrations.AddIndex(
            model_name='detalles_venta',
            index=models.Index(fields=['paquete', 'estado'], name='idx_detalles_paq_estado'),
        ),
        migrations.AddIndex(
            model_name='reservafecha',
            index=models.Index(fields=['paquete', 'fecha'], name='idx_reservafecha_paq_fecha'),
        ),
        migrations.AddIndex(
            model_name='solicitudretiro',
            index=models.Index(fields=['usuario', 'estado'], name='idx_retiro_usuario_estado'),
        ),
        migrations.AddIndex(
            model_name='solicitudretiro',
            index=models.Index(fields=['fecha_solicitud'], name='idx_retiro_fecha'),
        ),
        # Fase 6: Restricciones CheckConstraint y UniqueConstraint (sintaxis Django 6.0)
        migrations.AddConstraint(
            model_name='productos',
            constraint=models.CheckConstraint(condition=models.Q(stock__gte=0), name='productos_stock_no_negativo'),
        ),
        migrations.AddConstraint(
            model_name='productos',
            constraint=models.CheckConstraint(condition=models.Q(precio__gte=0), name='productos_precio_no_negativo'),
        ),
        migrations.AddConstraint(
            model_name='paqueteturistico',
            constraint=models.CheckConstraint(condition=models.Q(precio__gte=0), name='paqueteturistico_precio_no_negativo'),
        ),
        migrations.AddConstraint(
            model_name='paqueteturistico',
            constraint=models.CheckConstraint(condition=models.Q(capacidad__gt=0), name='paqueteturistico_capacidad_positiva'),
        ),
        migrations.AddConstraint(
            model_name='items',
            constraint=models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='items_cantidad_positiva'),
        ),
        migrations.AddConstraint(
            model_name='items',
            constraint=models.CheckConstraint(condition=models.Q(precio__gte=0), name='items_precio_no_negativo'),
        ),
        migrations.AddConstraint(
            model_name='items',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(producto__isnull=False, paquetes__isnull=True)
                    | models.Q(producto__isnull=True, paquetes__isnull=False)
                ),
                name='items_producto_o_paquete_exclusivo',
            ),
        ),
        migrations.AddConstraint(
            model_name='favoritos',
            constraint=models.UniqueConstraint(
                fields=['usuario', 'producto'],
                condition=models.Q(producto__isnull=False),
                name='favorito_unico_usuario_producto',
            ),
        ),
        migrations.AddConstraint(
            model_name='favoritos',
            constraint=models.UniqueConstraint(
                fields=['usuario', 'paquetes'],
                condition=models.Q(paquetes__isnull=False),
                name='favorito_unico_usuario_paquete',
            ),
        ),
        migrations.AddConstraint(
            model_name='favoritos',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(producto__isnull=False, paquetes__isnull=True)
                    | models.Q(producto__isnull=True, paquetes__isnull=False)
                ),
                name='favorito_producto_o_paquete_exclusivo',
            ),
        ),
        migrations.AddConstraint(
            model_name='venta',
            constraint=models.CheckConstraint(condition=models.Q(total__gte=0), name='venta_total_no_negativo'),
        ),
        migrations.AddConstraint(
            model_name='detalles_venta',
            constraint=models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='detalles_venta_cantidad_positiva'),
        ),
        migrations.AddConstraint(
            model_name='detalles_venta',
            constraint=models.CheckConstraint(condition=models.Q(precio_unitario__gte=0), name='detalles_venta_precio_no_negativo'),
        ),
        migrations.AddConstraint(
            model_name='detalles_venta',
            constraint=models.CheckConstraint(
                condition=~(models.Q(producto__isnull=False) & models.Q(paquete__isnull=False)),
                name='detalles_venta_un_solo_tipo',
            ),
        ),
        migrations.AddConstraint(
            model_name='reservafecha',
            constraint=models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='reservafecha_cantidad_positiva'),
        ),
        migrations.AddConstraint(
            model_name='experienciacalificacion',
            constraint=models.UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle'),
        ),
        migrations.AddConstraint(
            model_name='experienciacalificacion',
            constraint=models.CheckConstraint(
                condition=models.Q(puntuacion__gte=1, puntuacion__lte=5),
                name='exp_calificacion_puntuacion_1_5',
            ),
        ),
        migrations.AddConstraint(
            model_name='solicitudretiro',
            constraint=models.CheckConstraint(condition=models.Q(monto__gt=0), name='solicitud_retiro_monto_positivo'),
        ),
    ]
```

---

## 5. Verification Method

Once the M2 implementer applies the model, migration, and call-site edits:

1. **Django schema & migration consistency**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py sqlmigrate autenticacion 0020
   ```
   *Invalidation condition*: Any non-empty migration diff from `makemigrations --check --dry-run` indicates a mismatch between `models.py` and `0020`.
2. **Migration execution on both SQLite and PostgreSQL (including reverse test)**:
   ```bash
   python manage.py migrate
   python manage.py migrate autenticacion 0019
   python manage.py migrate
   ```
   And test data migration on a populated fixture DB containing: `Detalles_Venta` with `producto=0`/`paquete=0` and an orphaned ID, duplicate `Favoritos`, and duplicate `ExperienciaCalificacion`.
3. **Project test suite & new M2 tests**:
   ```bash
   python manage.py test autenticacion --noinput
   ```
   Add targeted tests in `autenticacion/tests.py` verifying:
   - `IntegrityError` on `Productos(stock=-1)`, `Productos(precio=-1)`, `PaqueteTuristico(precio=-1, capacidad=0)`, `Detalles_Venta(cantidad=0)`, `Venta(total=-1)`, `SolicitudRetiro(monto=0)`, duplicate `Favoritos`, duplicate `ExperienciaCalificacion`.
   - `ProtectedError` on deleting a `Usuario` with `Venta`/`SolicitudRetiro` or deleting a sold `Productos`/`PaqueteTuristico`.
   - `ExportarDespachoProveedorAPIView` returning HTTP 200/404 (not 500 `FieldError`) for both `detalles_ids` and `paquete_id` + `fecha`/`mes`.
4. **Verify no `git` source edits were made by this explorer**:
   - Confirmed via `git status -s` (only `.agents/` untracked in this exploration).

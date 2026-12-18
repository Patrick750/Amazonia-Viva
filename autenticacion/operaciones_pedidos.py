from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from .models import Detalles_Venta, Productos, Usuario
from .compras import entero_positivo

RETRACT_BUSINESS_DAYS = 5


def sumar_dias_habiles(fecha_inicio, dias_habiles=RETRACT_BUSINESS_DAYS):
    """Suma días hábiles (lunes a viernes) a una fecha."""
    actual = fecha_inicio
    restantes = max(0, int(dias_habiles))
    while restantes > 0:
        actual += timedelta(days=1)
        if actual.weekday() < 5:
            restantes -= 1
    return actual


def calcular_politica_cancelacion_tour(fecha_actividad, precio_total=None, fecha_referencia=None, agencia=False):
    """Calcula la política canónica de cancelación de tours en zona horaria America/Bogota."""
    if fecha_actividad is None:
        raise ValidationError('Fecha de actividad requerida.')
    if isinstance(fecha_actividad, str):
        try:
            fecha_actividad = date.fromisoformat(fecha_actividad)
        except ValueError as exc:
            raise ValidationError('Fecha de actividad inválida.') from exc
    elif isinstance(fecha_actividad, datetime):
        fecha_actividad = (
            timezone.localdate(fecha_actividad)
            if timezone.is_aware(fecha_actividad)
            else fecha_actividad.date()
        )

    hoy = fecha_referencia if fecha_referencia is not None else timezone.localdate()
    dias = (fecha_actividad - hoy).days
    if dias < 0:
        raise ValidationError('La reserva ya finalizó.')

    if agencia:
        porcentaje = 100
        etiqueta = 'Anulación por agencia: Reembolso del 100%'
    elif dias >= 30:
        porcentaje = 100
        etiqueta = '30 o más días antes: Reembolso del 100%'
    elif dias >= 15:
        porcentaje = 80
        etiqueta = '15 a 29 días antes: Reembolso del 80%'
    elif dias >= 7:
        porcentaje = 40
        etiqueta = '7 a 14 días antes: Reembolso del 40%'
    else:
        porcentaje = 0
        etiqueta = 'Menos de 7 días (0 a 6 días): Sin reembolso'

    monto_estimado = None
    if precio_total is not None:
        monto_estimado = (
            Decimal(str(precio_total)) * Decimal(porcentaje) / Decimal('100')
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    return {
        'dias_anticipacion': dias,
        'porcentaje_reembolso': porcentaje,
        'monto_reembolso_estimado': monto_estimado,
        'etiqueta': etiqueta,
        'cupos_restaurados': True,
    }


@transaction.atomic
def cambiar_producto(detalle_id, user, nuevo, proveedor=False):
    detalle_id = entero_positivo(detalle_id, 2147483647)
    inicial = get_object_or_404(Detalles_Venta, pk=detalle_id, producto__isnull=False)
    prod = get_object_or_404(Productos, pk=inicial.producto_id)
    if (proveedor and prod.proveedor_id != user.pk) or (not proveedor and inicial.venta.usuario_id != user.pk):
        raise PermissionDenied('Pedido ajeno.')
    # Orden estable de los titulares del saldo.
    for ident in sorted({prod.proveedor_id, inicial.venta.usuario_id}):
        Usuario.objects.select_for_update().get(pk=ident)
    detalle = Detalles_Venta.objects.select_for_update().get(pk=detalle_id)
    if not detalle.producto_id:
        raise ValidationError('Detalle sin producto asociado.')
    prod = Productos.objects.select_for_update().filter(pk=detalle.producto_id).first()
    if not prod:
        raise ValidationError('Producto no encontrado.')
    if detalle.venta.estado_pago not in ('Pagado', 'Simulado'):
        raise ValidationError('Pedido sin pago confirmado.')
    if nuevo == detalle.estado:
        return detalle
    transiciones = {'Pendiente de Empaque': {'Enviado', 'Cancelado', 'Rechazado'},
                    'Enviado': {'En Tránsito'}, 'En Tránsito': {'Llegó'},
                    'Llegó': {'Entregado'}, 'Entregado': {'Devuelto'}}
    if nuevo not in transiciones.get(detalle.estado, set()):
        raise ValidationError('Transición de pedido inválida.')
    if not proveedor and nuevo not in ('Cancelado', 'Devuelto'):
        raise PermissionDenied('Estado no permitido.')
    if nuevo in ('Cancelado', 'Rechazado'):
        prod.stock += detalle.cantidad
        prod.save(update_fields=['stock'])
    if nuevo == 'Devuelto' and not proveedor:
        fecha_ref_dt = detalle.entregado_en or detalle.venta.fecha
        fecha_entrega = timezone.localdate(fecha_ref_dt)
        fecha_limite = sumar_dias_habiles(fecha_entrega, RETRACT_BUSINESS_DAYS)
        if timezone.localdate() > fecha_limite:
            raise ValidationError({'error': 'El plazo de 5 días hábiles desde la entrega para solicitar la devolución ha vencido.'})
    update_fields = ['estado']
    detalle.estado = nuevo
    if nuevo == 'Entregado':
        detalle.entregado_en = timezone.now()
        update_fields.append('entregado_en')
    detalle.save(update_fields=update_fields)
    return detalle


@transaction.atomic
def cancelar_tour(detalle_id, user, agencia=False):
    from .models import PaqueteTuristico, ReservaFecha
    detalle_id = entero_positivo(detalle_id, 2147483647)
    inicial = get_object_or_404(Detalles_Venta, pk=detalle_id, paquete__isnull=False)
    paquete = get_object_or_404(PaqueteTuristico, pk=inicial.paquete_id)
    if (agencia and paquete.agencia_id != user.pk) or (not agencia and inicial.venta.usuario_id != user.pk):
        raise PermissionDenied('Reserva ajena.')
    for ident in sorted({paquete.agencia_id, inicial.venta.usuario_id}):
        Usuario.objects.select_for_update().get(pk=ident)
    detalle = Detalles_Venta.objects.select_for_update().get(pk=detalle_id)
    estado = 'Rechazado' if agencia else 'Cancelado'
    if detalle.estado == estado:
        return detalle
    if detalle.venta.estado_pago not in ('Pagado', 'Simulado') or detalle.estado != 'Confirmado':
        raise ValidationError('La reserva no está confirmada o ya finalizó. Cancele el pedido completo si está pendiente de pago.')
    reserva = ReservaFecha.objects.filter(venta=detalle.venta, paquete=paquete).first()
    if not reserva or reserva.fecha < timezone.localdate():
        raise ValidationError('La reserva ya finalizó.')
    PaqueteTuristico.objects.select_for_update().get(pk=paquete.pk)
    detalle.estado = estado
    detalle.save(update_fields=['estado'])
    return detalle

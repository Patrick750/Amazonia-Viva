import logging
from django.core.management.base import BaseCommand
from django.utils import timezone
from autenticacion.models import Venta
from autenticacion.compras import liberar_pedido

logger = logging.getLogger('autenticacion')


class Command(BaseCommand):
    help = 'Libera inventario y cupos de pedidos pendientes vencidos; ejecutar cada minuto.'

    def handle(self, *args, **options):
        ids = list(Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).order_by('pk').values_list('pk', flat=True))
        count = 0
        for pk in ids:
            try:
                if liberar_pedido(pk):
                    count += 1
            except Exception:
                logger.exception('Error al liberar pedido pendiente vencido #%s', pk)
        self.stdout.write(f'Pedidos liberados: {count}')

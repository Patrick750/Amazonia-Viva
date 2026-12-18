from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta, timezone as dt_timezone
from decimal import Decimal
import io
from threading import Barrier
from unittest.mock import MagicMock, patch
from uuid import uuid4
import json
import os
from urllib.parse import parse_qs, urlparse
import zipfile
import openpyxl
from PIL import Image
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import checks, mail, signing
from django.core.management import call_command
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.db.models import ProtectedError
from django.test import RequestFactory, TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from django.core.files.uploadedfile import SimpleUploadedFile
import cloudinary
from cloudinary import CloudinaryResource
from .models import (Agencia, Proveedor, Turista, Usuario, Categoria, Actividad, Categorias, PaqueteTuristico,
                     Productos, Venta, Detalles_Venta, ReservaFecha, Carrito, Items, Favoritos,
                     ExperienciaCalificacion, SolicitudRetiro, IntentosCredenciales, CambioEstadoRetiro,
                     EstandarPaquete, ModalidadTurismo, PrincipioEstandarPaquete, FuenteEstandarPaquete,
                     Recorrido, PuntoRecorrido, UbicacionCompartida)
from .vistas_recorridos import fecha_de_hoy
from .compras import procesar_compra, liberar_pedido
from .retiros import cambiar_estado
from .vistas_liquidacion import _calcular_saldos


def _png_bytes():
    buf = io.BytesIO()
    Image.new('RGB', (2, 2), color='green').save(buf, format='PNG')
    return buf.getvalue()


def fixtures():
    agencia = Agencia.objects.create_user(username='agencia', email='agencia@example.test', password='A-safe-pass-938!', nombre_agencia='Agencia')
    proveedor = Proveedor.objects.create_user(username='proveedor', email='proveedor@example.test', password='A-safe-pass-938!', nombre_empresa='Proveedor')
    turista = Turista.objects.create_user(username='turista', email='turista@example.test', password='A-safe-pass-938!', fecha_nacimiento='1990-01-01', numero_identidad='123456')
    otro = Turista.objects.create_user(username='otro', email='otro@example.test', password='A-safe-pass-938!', fecha_nacimiento='1990-01-01', numero_identidad='654321')
    categoria = Categorias.objects.create(nombre='Accesorios')
    producto = Productos.objects.create(nombre='Botas', sku='BO-1', precio='100.25', stock=3, disponible=True, categorias=categoria, proveedor=proveedor)
    paquete = PaqueteTuristico.objects.create(nombre='Selva', descripcion='Tour', precio='200.50', duracion='2 días', capacidad=3, ubicacion='Leticia', agencia=agencia, tipo_paquete='flexible')
    return agencia, proveedor, turista, otro, producto, paquete


def payload(producto, **kwargs):
    data = {
        'clave_operacion': str(uuid4()),
        'total': 1,
        'items': [{'tipo': 'producto', 'id': producto.pk, 'cantidad': 1, 'precio': 1}],
        'envio': {
            'nombre': 'Turista Prueba',
            'telefono': '3001234567',
            'direccion': 'Calle 10 # 20-30',
            'apto': '',
            'ciudad': 'Leticia',
        },
    }
    data.update(kwargs)
    return data


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, CHECKOUT_MODE='pending', ALLOW_WITHDRAWALS=True,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SecurityTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()
        self.client.force_authenticate(self.turista)

    def post_compra(self, data=None):
        return self.client.post('/api/venta/procesar/', data or payload(self.producto), format='json')

    def paid_detail(self):
        venta = Venta.objects.create(usuario=self.turista, total='100.25', estado='Completado', estado_pago='Pagado')
        return Detalles_Venta.objects.create(venta=venta, producto=self.producto, paquete=None, cantidad=1, precio_unitario='100.25', estado='Entregado')

    def retiro_payload(self, monto='50.00'):
        return {'monto': monto, 'metodo': 'nequi', 'datos_bancarios': {'cuenta': '3001234567', 'titular': 'Persona', 'numero': '123'}}

    def test_anonymous_cannot_mutate_or_access_private_api(self):
        self.client.force_authenticate(None)
        for method, path in [('put', f'/api/updatepack/{self.paquete.pk}/'), ('delete', f'/api/deletepack/{self.paquete.pk}/'), ('get', '/api/carrito/')]:
            with self.subTest(path=path):
                self.assertEqual(getattr(self.client, method)(path, {}, format='json').status_code, 401)

    def test_wrong_role_forbidden(self):
        for path, method in [(f'/api/updatepack/{self.paquete.pk}/', 'put'), (f'/api/productos/{self.producto.pk}/', 'delete'), ('/api/liquidacion/saldos/', 'get'), ('/api/experiencias/dashboard/', 'get'), ('/api/proveedor/gestion-logistica/exportar/', 'get')]:
            with self.subTest(path=path):
                self.assertEqual(getattr(self.client, method)(path, {}, format='json').status_code, 403)

    def test_other_agency_cannot_manage_package(self):
        agencia = Agencia.objects.create_user(username='otra-agencia', email='otra-agencia@example.test', nombre_agencia='Otra')
        self.client.force_authenticate(agencia)
        self.assertEqual(self.client.put(f'/api/updatepack/{self.paquete.pk}/', {'nombre': 'Robado'}, format='json').status_code, 404)
        self.assertEqual(self.client.delete(f'/api/deletepack/{self.paquete.pk}/').status_code, 404)
        self.paquete.refresh_from_db()
        self.assertEqual(self.paquete.nombre, 'Selva')

    def test_owner_cannot_transfer_package(self):
        self.client.force_authenticate(self.agencia)
        response = self.client.put(f'/api/updatepack/{self.paquete.pk}/', {'agencia': self.otro.pk, 'nombre': 'Propio'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.paquete.refresh_from_db()
        self.assertEqual(self.paquete.agencia_id, self.agencia.pk)

    def test_provider_creates_product_and_cannot_transfer_it(self):
        self.client.force_authenticate(self.proveedor)
        data = {'nombre': 'Sombrero', 'sku': 'SO-1', 'stock': 5, 'precio': '20.10', 'disponible': True,
                'categorias': self.producto.categorias_id, 'proveedor': self.otro.pk}
        response = self.client.post('/api/productos/', data, format='json')
        self.assertEqual(response.status_code, 201)
        creado = Productos.objects.get(nombre='Sombrero')
        self.assertEqual(creado.proveedor_id, self.proveedor.pk)
        response = self.client.put(f'/api/productos/{creado.pk}/', {'proveedor': self.otro.pk, 'precio': '30.10'}, format='json')
        self.assertEqual(response.status_code, 200)
        creado.refresh_from_db()
        self.assertEqual(creado.proveedor_id, self.proveedor.pk)

    def test_other_provider_cannot_mutate_product(self):
        otro = Proveedor.objects.create_user(username='otro-proveedor', email='otro-proveedor@example.test', nombre_empresa='Otro')
        self.client.force_authenticate(otro)
        self.assertEqual(self.client.delete(f'/api/productos/{self.producto.pk}/').status_code, 404)
        self.assertEqual(self.client.put(f'/api/productos/{self.producto.pk}/', {'stock': 99}, format='json').status_code, 404)

    def test_soft_delete_preserves_history(self):
        self.paid_detail()
        self.client.force_authenticate(self.proveedor)
        self.assertEqual(self.client.delete(f'/api/productos/{self.producto.pk}/').status_code, 204)
        self.producto.refresh_from_db()
        self.assertFalse(self.producto.disponible)
        self.assertEqual(Detalles_Venta.objects.count(), 1)

    def test_public_catalogs_available(self):
        self.client.force_authenticate(None)
        for path in ['/api/catalogo/tours/', '/api/catalogo/productos/', '/api/categorias-paquetes/', '/api/categorias-productos/', '/api/actividades/', f'/api/catalogo/tours/{self.paquete.pk}/', f'/api/catalogo/productos/{self.producto.pk}/']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_password_validation_and_hidden_password(self):
        self.client.force_authenticate(None)
        data = {'username': 'newperson', 'email': 'newperson@example.test', 'password': '123', 'fecha_nacimiento': '1991-01-01', 'numero_identidad': '777', 'acepta_terminos': True}
        response = self.client.post('/api/signup/turista/', data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('password', response.data)
        data['password'] = 'A-new-strong-pass-968!'
        self.assertEqual(self.client.post('/api/signup/turista/', data, format='json').status_code, 201)
        from .serializers import TuristaSerializers
        self.assertNotIn('password', TuristaSerializers(Turista.objects.get(email=data['email'])).data)

    def test_credentials_throttled(self):
        for _ in range(5):
            self.assertEqual(self.client.post('/api/confirmar-password/', {'password': 'wrong'}, format='json').status_code, 401)
        self.assertEqual(self.client.post('/api/confirmar-password/', {'password': 'wrong'}, format='json').status_code, 429)

    def test_login_throttled(self):
        self.client.force_authenticate(None)
        for _ in range(5):
            self.assertEqual(self.client.post('/api/login/', {'email': self.turista.email, 'password': 'wrong'}, format='json').status_code, 401)
        self.assertEqual(self.client.post('/api/login/', {'email': self.turista.email, 'password': 'wrong'}, format='json').status_code, 429)

    def test_logout_rejects_foreign_refresh(self):
        token = RefreshToken.for_user(self.otro)
        self.assertEqual(self.client.post('/api/logout/', {'refresh_token': str(token)}, format='json').status_code, 403)

    def test_refresh_rotation_and_logout(self):
        token = RefreshToken.for_user(self.turista)
        self.client.force_authenticate(None)
        response = self.client.post('/api/token/refresh/', {'refresh': str(token)}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('refresh', response.data)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': str(token)}, format='json').status_code, 401)
        self.client.force_authenticate(self.turista)
        self.assertEqual(self.client.post('/api/logout/', {'refresh_token': response.data['refresh']}, format='json').status_code, 205)

    def test_server_price_and_pending_payment(self):
        response = self.post_compra()
        self.assertEqual(response.status_code, 201)
        venta = Venta.objects.get()
        self.assertEqual(venta.total, Decimal('100.25'))
        self.assertEqual(venta.estado_pago, 'Pendiente')
        self.assertEqual(venta.estado, 'Pendiente')
        self.assertEqual(venta.detalles_venta.get().precio_unitario, Decimal('100.25'))
        self.assertEqual(venta.detalles_venta.get().estado, 'Pendiente de Pago')
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], 0)

    def test_invalid_quantities_and_identifiers_do_not_change_stock(self):
        for field, values in [('cantidad', [-1, 0, 1.5, '2', True, 1001, None]), ('id', [0, -1, '1', True, 999999])]:
            for value in values:
                with self.subTest(field=field, value=value):
                    data = payload(self.producto)
                    data['items'][0][field] = value
                    self.assertEqual(self.post_compra(data).status_code, 400)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)
        self.assertFalse(Venta.objects.exists())

    def test_unknown_type_and_duplicates_rejected(self):
        for tipo in ['desconocido', None]:
            data = payload(self.producto)
            data['items'][0]['tipo'] = tipo
            self.assertEqual(self.post_compra(data).status_code, 400)
        data = payload(self.producto)
        data['items'] *= 2
        self.assertEqual(self.post_compra(data).status_code, 400)

    def test_inactive_product_rejected(self):
        self.producto.disponible = False
        self.producto.save()
        self.assertEqual(self.post_compra().status_code, 400)

    def test_rollback_entire_purchase(self):
        data = payload(self.producto)
        data['items'].append({'tipo': 'producto', 'id': 999999, 'cantidad': 1})
        self.assertEqual(self.post_compra(data).status_code, 400)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)
        self.assertFalse(Venta.objects.exists())

    def test_unexpected_failure_rolls_back_and_hides_details(self):
        with patch('autenticacion.compras.Detalles_Venta.objects.create', side_effect=RuntimeError('private database password')):
            response = self.post_compra()
        self.assertEqual(response.status_code, 500)
        self.assertNotIn('private', str(response.data))
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)
        self.assertFalse(Venta.objects.exists())

    def test_idempotent_retry_and_conflicting_payload(self):
        data = payload(self.producto)
        self.assertEqual(self.post_compra(data).status_code, 201)
        data['total'], data['items'][0]['precio'] = -1000, -1
        self.assertEqual(self.post_compra(data).status_code, 200)
        self.assertEqual(Venta.objects.count(), 1)
        data['items'][0]['cantidad'] = 2
        self.assertEqual(self.post_compra(data).status_code, 400)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

    def test_partial_cart_preserved(self):
        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        selected = Items.objects.create(carrito=carrito, producto=self.producto, precio=1)
        remaining = Items.objects.create(carrito=carrito, paquetes=self.paquete, precio=1)
        pending_resp = self.post_compra()
        self.assertEqual(pending_resp.status_code, 201)
        self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
        self.assertEqual(self.client.post(f"/api/venta/{pending_resp.data['venta_id']}/cancelar/").status_code, 200)
        self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
        with override_settings(CHECKOUT_MODE='demo'):
            self.assertEqual(self.post_compra().status_code, 201)
        self.assertFalse(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())

    def test_cart_validates_quantity_and_uses_server_price(self):
        response = self.client.post('/api/carrito/', {'producto': self.producto.pk, 'precio': -1, 'cantidad': 1}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Items.objects.get().precio, Decimal(str(self.producto.precio)))
        self.assertEqual(self.client.patch(f'/api/carrito/{Items.objects.get().pk}/', {'cantidad': -1}, format='json').status_code, 400)
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.patch(f'/api/carrito/{Items.objects.get().pk}/', {'cantidad': 2}, format='json').status_code, 404)

    def tour_payload(self, fecha=None, cantidad=1):
        return payload(self.producto, items=[{'tipo': 'tour', 'id': self.paquete.pk, 'cantidad': cantidad, 'fecha_reserva': fecha or str(timezone.localdate() + timedelta(days=10))}])

    def test_tour_fee_and_pending_capacity(self):
        response = self.post_compra(self.tour_payload(cantidad=2))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Venta.objects.get().total, Decimal('405.00'))
        self.assertEqual(self.post_compra(self.tour_payload(cantidad=2)).status_code, 400)
        self.assertEqual(ReservaFecha.objects.count(), 1)

    def test_invalid_tour_date_or_inactive(self):
        for fecha in ['bad-date', str(timezone.localdate()), str(timezone.localdate() - timedelta(days=1))]:
            self.assertEqual(self.post_compra(self.tour_payload(fecha)).status_code, 400)
        self.paquete.activo = False
        self.paquete.save()
        self.assertEqual(self.post_compra(self.tour_payload()).status_code, 400)

    def test_fixed_tour_date_cannot_be_changed(self):
        self.paquete.tipo_paquete = 'fijo'
        self.paquete.fecha_realizacion = timezone.localdate() + timedelta(days=10)
        self.paquete.save()
        self.assertEqual(self.post_compra(self.tour_payload(str(timezone.localdate() + timedelta(days=20)))).status_code, 400)

    def test_expiry_releases_stock_once(self):
        self.post_compra()
        venta = Venta.objects.get()
        self.assertTrue(liberar_pedido(venta.pk))
        self.assertFalse(liberar_pedido(venta.pk))
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)
        venta.refresh_from_db()
        self.assertEqual(venta.estado_pago, 'Fallido')

    def test_expiry_releases_tour_capacity(self):
        self.post_compra(self.tour_payload(cantidad=3))
        liberar_pedido(Venta.objects.get().pk)
        self.assertFalse(ReservaFecha.objects.exists())
        self.assertEqual(self.post_compra(self.tour_payload(cantidad=3)).status_code, 201)

    @override_settings(CHECKOUT_MODE='demo')
    def test_demo_is_identified_and_not_liquidable(self):
        self.post_compra()
        detalle = Detalles_Venta.objects.get()
        detalle.estado = 'Entregado'
        detalle.save()
        self.assertEqual(Venta.objects.get().estado_pago, 'Simulado')
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], 0)

    @override_settings(CHECKOUT_MODE='disabled')
    def test_checkout_suspended(self):
        self.assertEqual(self.post_compra().status_code, 503)
        self.assertFalse(Venta.objects.exists())

    def test_feedback_and_evidence_ownership(self):
        detalle = self.paid_detail()
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.get(f'/api/experiencias/{detalle.pk}/feedback/').status_code, 404)
        self.assertEqual(self.client.post(f'/api/experiencias/{detalle.pk}/feedback/', {'puntuacion': 5}, format='json').status_code, 404)
        self.assertEqual(self.client.get(f'/api/experiencias/{detalle.pk}/zip/').status_code, 403)
        self.client.force_authenticate(self.agencia)
        self.assertEqual(self.client.post(f'/api/experiencias/{detalle.pk}/evidencia/', {}, format='multipart').status_code, 403)

    def test_invalid_feedback_rating(self):
        detalle = self.paid_detail()
        for rating in [0, 6, '5', True]:
            self.assertEqual(self.client.post(f'/api/experiencias/{detalle.pk}/feedback/', {'puntuacion': rating}, format='json').status_code, 400)

    def test_withdrawal_pending_and_paid_remain_deducted(self):
        self.paid_detail()
        self.client.force_authenticate(self.proveedor)
        self.assertEqual(self.client.post('/api/liquidacion/solicitar-retiro/', self.retiro_payload(), format='json').status_code, 201)
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], Decimal('42.23'))
        self.assertEqual(self.client.post('/api/liquidacion/solicitar-retiro/', self.retiro_payload(), format='json').status_code, 400)
        operator = Usuario.objects.create_user(username='staff', email='staff@example.test', is_staff=True)
        retiro = SolicitudRetiro.objects.get()
        cambiar_estado(retiro.pk, 'Procesando', operator)
        cambiar_estado(retiro.pk, 'Pagado', operator)
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], Decimal('42.23'))
        self.assertEqual(CambioEstadoRetiro.objects.count(), 3)
        with self.assertRaises(ValidationError):
            cambiar_estado(retiro.pk, 'Cancelado', operator)

    def test_rejected_withdrawal_releases_funds(self):
        self.paid_detail()
        self.client.force_authenticate(self.proveedor)
        self.client.post('/api/liquidacion/solicitar-retiro/', self.retiro_payload(), format='json')
        operator = Usuario.objects.create_user(username='staff', email='staff@example.test', is_staff=True)
        cambiar_estado(SolicitudRetiro.objects.get().pk, 'Rechazado', operator)
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], Decimal('92.23'))

    def test_invalid_withdrawals(self):
        self.paid_detail()
        self.client.force_authenticate(self.proveedor)
        for monto in ['-1', '0', 'NaN', 'Infinity', '1.001', '9999999999999999999']:
            with self.subTest(monto=monto):
                self.assertEqual(self.client.post('/api/liquidacion/solicitar-retiro/', self.retiro_payload(monto), format='json').status_code, 400)
        data = self.retiro_payload()
        data['metodo'] = 'unknown'
        self.assertEqual(self.client.post('/api/liquidacion/solicitar-retiro/', data, format='json').status_code, 400)
        data = self.retiro_payload()
        data['datos_bancarios'] = {}
        self.assertEqual(self.client.post('/api/liquidacion/solicitar-retiro/', data, format='json').status_code, 400)
        self.assertFalse(SolicitudRetiro.objects.exists())

    @override_settings(ALLOW_WITHDRAWALS=False)
    def test_withdrawals_suspended(self):
        self.client.force_authenticate(self.proveedor)
        self.assertEqual(self.client.post('/api/liquidacion/solicitar-retiro/', self.retiro_payload(), format='json').status_code, 503)

    def test_refund_not_liquidable(self):
        detalle = self.paid_detail()
        detalle.estado = 'Reembolsado'
        detalle.save()
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], 0)

    def test_provider_cannot_reject_pending_payment(self):
        self.post_compra()
        self.client.force_authenticate(self.proveedor)
        response = self.client.post('/api/proveedor/gestion-logistica/anular/', {'id_detalle': Detalles_Venta.objects.get().pk}, format='json')
        self.assertEqual(response.status_code, 400)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

    def test_product_rejection_restores_stock_only_once(self):
        detalle = self.paid_detail()
        detalle.estado = 'Pendiente de Empaque'
        detalle.save()
        self.client.force_authenticate(self.proveedor)
        data = {'id_detalle': detalle.pk}
        for _ in range(2):
            self.assertEqual(self.client.post('/api/proveedor/gestion-logistica/anular/', data, format='json').status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 4)

    def test_unverified_notification_route_absent(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post('/api/pagos/webhook/', {'estado': 'Pagado'}, format='json').status_code, 404)
        self.assertFalse(Venta.objects.exists())

    def test_product_purchase_requires_valid_shipping_and_persists_envio(self):
        sin_envio = payload(self.producto)
        sin_envio.pop('envio')
        self.assertEqual(self.post_compra(sin_envio).status_code, 400)

        incompleto = payload(self.producto, envio={
            'nombre': 'Ab', 'telefono': '123', 'direccion': 'Cll', 'apto': '', 'ciudad': 'L',
        })
        self.assertEqual(self.post_compra(incompleto).status_code, 400)
        self.assertFalse(Venta.objects.exists())

        envio_valido = {
            'nombre': '  Ana María & Ríos <Amazonas>  ',
            'telefono': '3109876543',
            'direccion': 'Carrera 8 # 12-34',
            'apto': 'Apto 402',
            'ciudad': 'Otra',
        }
        resp = self.post_compra(payload(self.producto, envio=envio_valido))
        self.assertEqual(resp.status_code, 201)
        venta = Venta.objects.get(pk=resp.data['venta_id'])
        self.assertEqual(venta.envio_nombre, 'Ana María & Ríos <Amazonas>')
        self.assertEqual(venta.envio_telefono, '3109876543')
        self.assertEqual(venta.envio_direccion, 'Carrera 8 # 12-34')
        self.assertEqual(venta.envio_apto, 'Apto 402')
        self.assertEqual(venta.envio_ciudad, 'Otra')

        # Al confirmarse pagado, debe exponerse en vistas de comprador, proveedor y reportes.
        venta.estado = 'Completado'
        venta.estado_pago = 'Pagado'
        venta.save(update_fields=['estado', 'estado_pago'])
        detalle = venta.detalles_venta.get()
        detalle.estado = 'Pendiente de Empaque'
        detalle.save(update_fields=['estado'])

        mis_prods = self.client.get('/api/mis-productos/')
        self.assertEqual(mis_prods.status_code, 200)
        self.assertEqual(mis_prods.data[0]['envio'], {
            'nombre': 'Ana María & Ríos <Amazonas>',
            'telefono': '3109876543',
            'direccion': 'Carrera 8 # 12-34',
            'apto': 'Apto 402',
            'ciudad': 'Otra',
        })

        self.client.force_authenticate(self.proveedor)
        logistica = self.client.get('/api/proveedor/gestion-logistica/')
        self.assertEqual(logistica.status_code, 200)
        turista_info = logistica.data['reservasAgrupadas'][0]['reservasPorFecha'][0]['turistas'][0]
        self.assertEqual(turista_info['envio']['ciudad'], 'Otra')
        self.assertEqual(turista_info['envio']['direccion'], 'Carrera 8 # 12-34')

        for formato in ('CSV', 'XLS', 'PDF'):
            exp = self.client.post(
                '/api/proveedor/gestion-logistica/exportar/',
                {'detalles_ids': [detalle.pk], 'formato': formato},
                format='json',
            )
            self.assertEqual(exp.status_code, 200)
            if formato == 'CSV':
                texto = exp.content.decode('utf-8-sig')
                self.assertIn('Carrera 8 # 12-34, Apto 402', texto)
                self.assertIn('3109876543', texto)
                self.assertIn('Otra', texto)

    def test_tour_only_purchase_does_not_require_shipping(self):
        data = self.tour_payload()
        data.pop('envio', None)
        resp = self.post_compra(data)
        self.assertEqual(resp.status_code, 201)
        venta = Venta.objects.get(pk=resp.data['venta_id'])
        self.assertEqual(venta.envio_nombre, '')
        self.assertEqual(venta.envio_telefono, '')
        self.assertEqual(venta.envio_direccion, '')
        self.assertEqual(venta.envio_apto, '')
        self.assertEqual(venta.envio_ciudad, '')

    def test_idempotency_conflict_on_changed_shipping_address(self):
        data = payload(self.producto)
        self.assertEqual(self.post_compra(data).status_code, 201)
        data['envio'] = dict(data['envio'], direccion='Otra Calle 99 # 1-2')
        self.assertEqual(self.post_compra(data).status_code, 400)

    def test_expired_pending_order_auto_released_on_retry_and_duplicate_active_blocked(self):
        data_1 = payload(self.producto)
        resp_1 = self.post_compra(data_1)
        self.assertEqual(resp_1.status_code, 201)
        venta_1 = Venta.objects.get(pk=resp_1.data['venta_id'])

        # Pedido activo pendiente: endpoint /api/venta/pendiente/ lo devuelve y otro intento con distinta clave da 400 con venta_id.
        pendiente_resp = self.client.get('/api/venta/pendiente/')
        self.assertEqual(pendiente_resp.status_code, 200)
        self.assertEqual(pendiente_resp.data['venta_id'], venta_1.pk)

        dup = self.post_compra(payload(self.producto))
        self.assertEqual(dup.status_code, 400)
        self.assertEqual(dup.data['venta_id'], venta_1.pk)
        self.assertEqual(Venta.objects.count(), 1)

        # Otro comprador no ve ni puede usar ese pedido pendiente.
        self.client.force_authenticate(self.otro)
        self.assertIsNone(self.client.get('/api/venta/pendiente/').data['venta_id'])
        self.client.force_authenticate(self.turista)

        # Si el pedido expiró aunque el cron aún no haya corrido, el reintento lo libera automáticamente.
        Venta.objects.filter(pk=venta_1.pk).update(vence_en=timezone.now() - timedelta(minutes=1))
        self.assertIsNone(self.client.get('/api/venta/pendiente/').data['venta_id'])

        # Reintentar con la clave del pedido expirado/fallido es rechazado con 400.
        resp_2 = self.post_compra(payload(self.producto))
        self.assertEqual(resp_2.status_code, 201)
        venta_1.refresh_from_db()
        self.assertEqual(venta_1.estado_pago, 'Fallido')
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

        self.assertEqual(self.post_compra(data_1).status_code, 400)

    def test_expirar_pedidos_command_releases_only_expired_and_preserves_cart(self):
        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        item_prod = Items.objects.create(carrito=carrito, producto=self.producto, precio=1)
        self.assertEqual(self.post_compra().status_code, 201)
        vencida = Venta.objects.get()
        Venta.objects.filter(pk=vencida.pk).update(vence_en=timezone.now() - timedelta(minutes=5))

        self.client.force_authenticate(self.otro)
        self.assertEqual(self.post_compra(self.tour_payload(cantidad=2)).status_code, 201)
        vigente = Venta.objects.exclude(pk=vencida.pk).get()

        # Venta heredada sin vence_en no debe expirar.
        sin_vencimiento = Venta.objects.create(
            usuario=self.otro, total=Decimal('50.00'), estado='Pendiente', estado_pago='Pendiente', vence_en=None,
        )

        call_command('expirar_pedidos')

        vencida.refresh_from_db()
        vigente.refresh_from_db()
        sin_vencimiento.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(vencida.estado_pago, 'Fallido')
        self.assertEqual(vigente.estado_pago, 'Pendiente')
        self.assertEqual(sin_vencimiento.estado_pago, 'Pendiente')
        self.assertEqual(self.producto.stock, 3)
        self.assertTrue(Items.objects.filter(pk=item_prod.pk).exists())


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, CHECKOUT_MODE='pending', ALLOW_WITHDRAWALS=True,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class ConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()

    def concurrent(self, operation):
        barrier = Barrier(2)
        def worker(index):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return operation(index)
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(worker, [0, 1]))

    def purchase(self, user, data):
        try:
            procesar_compra(user, data)
            return True
        except ValidationError:
            return False

    @skipUnlessDBFeature('has_select_for_update')
    def test_two_purchases_cannot_oversell_stock(self):
        self.producto.stock = 1
        self.producto.save()
        data = [payload(self.producto), payload(self.producto)]
        result = self.concurrent(lambda i: self.purchase([self.turista, self.otro][i], data[i]))
        self.assertEqual(sorted(result), [False, True])
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 0)
        self.assertEqual(Venta.objects.count(), 1)

    @skipUnlessDBFeature('has_select_for_update')
    def test_concurrent_retries_only_one_sale(self):
        data = payload(self.producto)
        result = self.concurrent(lambda i: self.purchase(self.turista, data))
        self.assertEqual(result, [True, True])
        self.assertEqual(Venta.objects.count(), 1)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

    @skipUnlessDBFeature('has_select_for_update')
    def test_two_reservations_cannot_exceed_capacity(self):
        self.paquete.capacidad = 1
        self.paquete.save()
        data = [payload(self.producto, items=[{'tipo': 'paquete', 'id': self.paquete.pk, 'cantidad': 1, 'fecha_reserva': str(timezone.localdate() + timedelta(days=10))}]) for _ in range(2)]
        result = self.concurrent(lambda i: self.purchase([self.turista, self.otro][i], data[i]))
        self.assertEqual(sorted(result), [False, True])
        self.assertEqual(ReservaFecha.objects.count(), 1)

    @skipUnlessDBFeature('has_select_for_update')
    def test_two_withdrawals_cannot_overcommit_balance(self):
        venta = Venta.objects.create(usuario=self.turista, total='100.25', estado='Completado', estado_pago='Pagado')
        Detalles_Venta.objects.create(venta=venta, producto=self.producto, paquete=None, cantidad=1, precio_unitario='100.25', estado='Entregado')
        def operation(index):
            client = APIClient()
            client.force_authenticate(self.proveedor)
            return client.post('/api/liquidacion/solicitar-retiro/', {'monto': '60.00', 'metodo': 'nequi', 'datos_bancarios': {'cuenta': '3001234567', 'titular': 'Persona', 'numero': '123'}}, format='json').status_code
        self.assertEqual(sorted(self.concurrent(operation)), [201, 400])
        self.assertEqual(SolicitudRetiro.objects.count(), 1)


    @skipUnlessDBFeature('has_select_for_update')
    @override_settings(PAYMENT_PROVIDER='wompi', WOMPI_ENVIRONMENT='prod', WOMPI_PUBLIC_KEY='pub_prod_fixture',
                       WOMPI_PRIVATE_KEY='prv_prod_fixture', WOMPI_INTEGRITY_SECRET='fixture-integrity-secret',
                       WOMPI_EVENTS_SECRET='fixture-events-secret', WOMPI_REDIRECT_URL='https://store.example.test/pago')
    def test_concurrent_webhooks_confirm_once(self):
        from .wompi import procesar_evento
        from .models import EventoPago
        import hashlib
        venta, _ = procesar_compra(self.turista, payload(self.producto))
        data = {'id': 'concurrent-fixture-001', 'status': 'APPROVED', 'reference': str(venta.referencia_pago),
                'currency': 'COP', 'amount_in_cents': 10025, 'finalized_at': timezone.now().isoformat()}
        timestamp = int(timezone.now().timestamp())
        checksum = hashlib.sha256(f"{data['id']}APPROVED10025{timestamp}fixture-events-secret".encode()).hexdigest()
        event = {'event': 'transaction.updated', 'environment': 'prod', 'timestamp': timestamp,
                 'data': {'transaction': data}, 'signature': {'properties': ['transaction.id', 'transaction.status', 'transaction.amount_in_cents'], 'checksum': checksum}}
        with patch('autenticacion.wompi.consultar_transaccion', return_value=data):
            self.concurrent(lambda i: procesar_evento(event))
        venta.refresh_from_db()
        self.assertEqual(venta.estado_pago, 'Pagado')
        self.assertEqual(EventoPago.objects.count(), 1)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, CHECKOUT_MODE='pending', PAYMENT_PROVIDER='wompi',
                   WOMPI_ENVIRONMENT='prod', WOMPI_PUBLIC_KEY='pub_prod_fixture', WOMPI_PRIVATE_KEY='prv_prod_fixture',
                   WOMPI_INTEGRITY_SECRET='fixture-integrity-secret', WOMPI_EVENTS_SECRET='fixture-events-secret',
                   WOMPI_REDIRECT_URL='https://store.example.test/pago',
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class WompiTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()
        self.client.force_authenticate(self.turista)
        response = self.client.post('/api/venta/procesar/', payload(self.producto), format='json')
        self.assertEqual(response.status_code, 201)
        self.venta = Venta.objects.get()
        self.checkout = response.data['checkout_url']
        self.client.force_authenticate(None)

    def transaction(self, estado='APPROVED', **changes):
        data = {'id': 'fixture-transaction-001', 'status': estado, 'reference': str(self.venta.referencia_pago),
                'amount_in_cents': int(self.venta.total * 100), 'currency': 'COP',
                'finalized_at': timezone.now().isoformat()}
        data.update(changes)
        return data

    def event(self, data=None, environment='prod', properties=None):
        from django.conf import settings
        import hashlib
        data = data or self.transaction()
        props = properties or ['transaction.id', 'transaction.status', 'transaction.amount_in_cents']
        timestamp = int(timezone.now().timestamp())
        values = ''.join(str(data[p.split('.')[1]]) for p in props)
        checksum = hashlib.sha256((values + str(timestamp) + settings.WOMPI_EVENTS_SECRET).encode()).hexdigest()
        return {'event': 'transaction.updated', 'environment': environment, 'data': {'transaction': data},
                'timestamp': timestamp, 'signature': {'properties': props, 'checksum': checksum}}

    def webhook(self, event=None, transaction_data=None):
        with patch('autenticacion.wompi.consultar_transaccion', return_value=transaction_data or self.transaction()) as api:
            response = self.client.post('/api/pagos/wompi/webhook/', event or self.event(), format='json')
        return response, api

    def test_checkout_amount_signature_and_expiration(self):
        from urllib.parse import urlsplit, parse_qs
        import hashlib
        values = parse_qs(urlsplit(self.checkout).query)
        self.assertEqual(values['amount-in-cents'], ['10025'])
        self.assertEqual(values['public-key'], ['pub_prod_fixture'])
        self.assertNotIn('prv_', self.checkout)
        signature = hashlib.sha256((str(self.venta.referencia_pago) + '10025COP' + values['expiration-time'][0] + 'fixture-integrity-secret').encode()).hexdigest()
        self.assertEqual(values['signature:integrity'], [signature])
        self.assertIn(f'venta_id={self.venta.pk}', values['redirect-url'][0])

    def test_invalid_checksum_cannot_modify_or_call_provider(self):
        event = self.event()
        event['signature']['checksum'] = '0' * 64
        response, api = self.webhook(event)
        self.assertEqual(response.status_code, 400)
        api.assert_not_called()
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Pendiente')

    def test_approved_notification_and_retry_only_one_effect(self):
        from .models import EventoPago
        event = self.event()
        self.assertEqual(self.webhook(event)[0].status_code, 200)
        response, api = self.webhook(event)
        self.assertEqual(response.status_code, 200)
        api.assert_not_called()
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Pagado')
        self.assertEqual(self.venta.detalles_venta.get().estado, 'Pendiente de Empaque')
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)
        self.assertEqual(EventoPago.objects.count(), 1)

    def test_wrong_amount_currency_reference_or_environment_rejected(self):
        cases = [{'amount_in_cents': 1}, {'currency': 'USD'}, {'reference': str(uuid4())}, {'reference': 'not-a-uuid'}]
        for changes in cases:
            with self.subTest(changes=changes):
                self.assertEqual(self.webhook(transaction_data=self.transaction(**changes))[0].status_code, 400)
        response, api = self.webhook(self.event(environment='test'))
        self.assertEqual(response.status_code, 400)
        api.assert_not_called()
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Pendiente')

    def test_reference_from_api_prevents_unsigned_reference_tampering(self):
        # Reference is not among the default signed properties, so use the API value.
        event = self.event()
        event['data']['transaction']['reference'] = str(uuid4())
        self.assertEqual(self.webhook(event)[0].status_code, 200)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Pagado')

    def test_signature_supports_dynamic_property_order(self):
        event = self.event(properties=['transaction.amount_in_cents', 'transaction.currency', 'transaction.id', 'transaction.status'])
        event['signature']['checksum'] = event['signature']['checksum'].upper()
        self.assertEqual(self.webhook(event)[0].status_code, 200)

    def test_declined_payment_releases_stock_once(self):
        data = self.transaction('DECLINED')
        event = self.event(data)
        for _ in range(2):
            self.assertEqual(self.webhook(event, data)[0].status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Fallido')

    def test_expired_then_approved_requires_review_without_consuming_stock(self):
        liberar_pedido(self.venta.pk)
        self.assertEqual(self.webhook()[0].status_code, 200)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Revision')
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], 0)

    def test_late_approval_releases_reservation_and_requires_review(self):
        data = self.transaction(finalized_at=(self.venta.vence_en + timedelta(minutes=1)).isoformat())
        self.assertEqual(self.webhook(self.event(data), data)[0].status_code, 200)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Revision')
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)

    def test_voided_payment_excluded_from_liquidation(self):
        self.webhook()
        detalle = self.venta.detalles_venta.get()
        detalle.estado = 'Entregado'
        detalle.save()
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], Decimal('92.23'))
        data = self.transaction('VOIDED')
        self.assertEqual(self.webhook(self.event(data), data)[0].status_code, 200)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Reembolsado')
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], 0)

    @override_settings(WOMPI_ENVIRONMENT='test', WOMPI_PUBLIC_KEY='pub_test_fixture', WOMPI_PRIVATE_KEY='prv_test_fixture')
    def test_sandbox_payment_not_real_or_liquidable(self):
        self.venta.ambiente_pago = 'test'
        self.venta.save()
        self.assertEqual(self.webhook(self.event(environment='test'))[0].status_code, 200)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Simulado')

    def test_missing_or_invalid_finalization_rejected(self):
        for value in ['', 'not-a-date', '2026-01-01T00:00:00']:
            data = self.transaction(finalized_at=value)
            self.assertEqual(self.webhook(self.event(data), data)[0].status_code, 400)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Pendiente')

    def test_status_requires_purchaser(self):
        path = f'/api/venta/{self.venta.pk}/estado/'
        self.assertEqual(self.client.get(path).status_code, 401)
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.client.force_authenticate(self.turista)
        self.assertEqual(self.client.get(path).data['estado_pago'], 'Pendiente')

    def test_pending_order_cancellation_releases_and_late_payment_needs_review(self):
        self.client.force_authenticate(self.turista)
        path = f'/api/venta/{self.venta.pk}/cancelar/'
        self.assertEqual(self.client.post(path).status_code, 200)
        self.assertEqual(self.client.post(path).status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)
        self.client.force_authenticate(None)
        self.assertEqual(self.webhook()[0].status_code, 200)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Revision')

    def test_other_user_cannot_cancel_pending_order(self):
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.post(f'/api/venta/{self.venta.pk}/cancelar/').status_code, 404)

    def test_provider_outage_does_not_modify_sale(self):
        from .wompi import WompiUnavailable
        with patch('autenticacion.wompi.consultar_transaccion', side_effect=WompiUnavailable()):
            response = self.client.post('/api/pagos/wompi/webhook/', self.event(), format='json')
        self.assertEqual(response.status_code, 503)
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado_pago, 'Pendiente')

    def test_private_api_headers_timeout_and_no_redirect(self):
        from .wompi import consultar_transaccion
        with patch('autenticacion.wompi.requests.get') as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {'data': self.transaction()}
            self.assertEqual(consultar_transaccion('fixture-transaction-001')['status'], 'APPROVED')
            args, kwargs = get.call_args
            self.assertEqual(args[0], 'https://production.wompi.co/v1/transactions/fixture-transaction-001')
            self.assertEqual(kwargs['headers']['Authorization'], 'Bearer prv_prod_fixture')
            self.assertFalse(kwargs['allow_redirects'])
            self.assertEqual(kwargs['timeout'], (3, 10))

    @override_settings(WOMPI_PRIVATE_KEY='')
    def test_missing_credentials_blocks_new_checkout_before_reserving(self):
        self.client.force_authenticate(self.turista)
        response = self.client.post('/api/venta/procesar/', payload(self.producto), format='json')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(Venta.objects.count(), 1)

    def test_pending_checkout_preserves_cart_and_wompi_approval_clears_only_purchased_items(self):
        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        comprado = Items.objects.create(carrito=carrito, producto=self.producto, cantidad=1, precio=self.producto.precio)
        conservado = Items.objects.create(carrito=carrito, paquetes=self.paquete, cantidad=1, precio=self.paquete.precio)

        # Mientras está pendiente o si es rechazado, el carrito no se borra.
        self.assertTrue(Items.objects.filter(pk=comprado.pk).exists())
        self.assertTrue(Items.objects.filter(pk=conservado.pk).exists())

        # Al aprobarse por Wompi, solo se limpia el artículo comprado.
        self.assertEqual(self.webhook()[0].status_code, 200)
        self.assertFalse(Items.objects.filter(pk=comprado.pk).exists())
        self.assertTrue(Items.objects.filter(pk=conservado.pk).exists())

    def test_declined_wompi_webhook_preserves_cart_items(self):
        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        item_prod = Items.objects.create(carrito=carrito, producto=self.producto, cantidad=1, precio=self.producto.precio)
        data = self.transaction('DECLINED')
        self.assertEqual(self.webhook(self.event(data), data)[0].status_code, 200)
        self.assertTrue(Items.objects.filter(pk=item_prod.pk).exists())

    def test_voided_paid_product_restores_stock_once_and_marks_reembolsado(self):
        self.assertEqual(self.webhook()[0].status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

        void_data = self.transaction('VOIDED', id='fixture-void-001')
        void_event = self.event(void_data)
        self.assertEqual(self.webhook(void_event, void_data)[0].status_code, 200)

        self.producto.refresh_from_db()
        self.venta.refresh_from_db()
        detalle = self.venta.detalles_venta.get()
        self.assertEqual(self.producto.stock, 3)
        self.assertEqual(self.venta.estado_pago, 'Reembolsado')
        self.assertEqual(self.venta.estado, 'Cancelado')
        self.assertEqual(detalle.estado, 'Reembolsado')

        # Reintento idéntico y segundo webhook VOIDED distinto no duplican la reposición de stock.
        self.assertEqual(self.webhook(void_event, void_data)[0].status_code, 200)
        void_data_2 = self.transaction('VOIDED', id='fixture-void-002')
        self.assertEqual(self.webhook(self.event(void_data_2), void_data_2)[0].status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)

    def test_voided_mixed_order_sets_reembolso_on_package_and_reembolsado_on_product(self):
        self.client.force_authenticate(self.turista)
        fecha_tour = str(timezone.localdate() + timedelta(days=10))
        mix_payload = payload(
            self.producto,
            items=[
                {'tipo': 'producto', 'id': self.producto.pk, 'cantidad': 1},
                {'tipo': 'tour', 'id': self.paquete.pk, 'cantidad': 2, 'fecha_reserva': fecha_tour},
            ],
        )
        resp = self.client.post('/api/venta/procesar/', mix_payload, format='json')
        self.assertEqual(resp.status_code, 201)
        mix_venta = Venta.objects.get(pk=resp.data['venta_id'])
        self.client.force_authenticate(None)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 1)

        approved = {
            'id': 'fixture-mix-app',
            'status': 'APPROVED',
            'reference': str(mix_venta.referencia_pago),
            'amount_in_cents': int(mix_venta.total * 100),
            'currency': 'COP',
            'finalized_at': timezone.now().isoformat(),
        }
        self.assertEqual(self.webhook(self.event(approved), approved)[0].status_code, 200)
        self.assertEqual(ReservaFecha.objects.filter(venta=mix_venta).count(), 1)

        voided = dict(approved, id='fixture-mix-void', status='VOIDED')
        self.assertEqual(self.webhook(self.event(voided), voided)[0].status_code, 200)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)
        det_prod = mix_venta.detalles_venta.get(producto=self.producto)
        det_paq = mix_venta.detalles_venta.get(paquete=self.paquete)
        self.assertEqual(det_prod.estado, 'Reembolsado')
        self.assertEqual(det_paq.estado, 'Reembolso')
        self.assertEqual(ReservaFecha.objects.filter(venta=mix_venta).count(), 0)

    def test_voided_does_not_double_restore_cancelled_or_delivered_product(self):
        # Subcaso A: cancelado manualmente antes de VOIDED -> stock ya repuesto, VOIDED no lo duplica.
        self.assertEqual(self.webhook()[0].status_code, 200)
        detalle = self.venta.detalles_venta.get()
        self.client.force_authenticate(self.turista)
        self.assertEqual(self.client.post('/api/mis-productos/cancelar/', {'id_detalle': detalle.pk}, format='json').status_code, 200)
        self.client.force_authenticate(None)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)

        voided = self.transaction('VOIDED', id='fixture-void-cancel')
        self.assertEqual(self.webhook(self.event(voided), voided)[0].status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)

        # Subcaso B: producto ya entregado -> VOIDED marca Reembolsado pero NO repone stock físico.
        self.client.force_authenticate(self.turista)
        resp_2 = self.client.post('/api/venta/procesar/', payload(self.producto), format='json')
        self.assertEqual(resp_2.status_code, 201)
        venta_2 = Venta.objects.get(pk=resp_2.data['venta_id'])
        self.client.force_authenticate(None)
        app_2 = {
            'id': 'fixture-app-deliv',
            'status': 'APPROVED',
            'reference': str(venta_2.referencia_pago),
            'amount_in_cents': int(venta_2.total * 100),
            'currency': 'COP',
            'finalized_at': timezone.now().isoformat(),
        }
        self.assertEqual(self.webhook(self.event(app_2), app_2)[0].status_code, 200)
        det_2 = venta_2.detalles_venta.get()
        det_2.estado = 'Entregado'
        det_2.save(update_fields=['estado'])
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

        void_2 = dict(app_2, id='fixture-void-deliv', status='VOIDED')
        self.assertEqual(self.webhook(self.event(void_2), void_2)[0].status_code, 200)
        self.producto.refresh_from_db()
        det_2.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)
        self.assertEqual(det_2.estado, 'Reembolsado')
        self.assertEqual(_calcular_saldos(self.proveedor)['saldo_disponible'], 0)

    def test_checkout_url_expiration_always_utc_z_under_bogota_tz(self):
        from urllib.parse import urlsplit, parse_qs
        from .wompi import checkout_url

        self.venta.refresh_from_db()
        url = checkout_url(self.venta)
        exp = parse_qs(urlsplit(url).query)['expiration-time'][0]
        self.assertTrue(exp.endswith('Z'))
        self.assertNotIn('-05:00', exp)


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class EstandarPaquetesTests(TestCase):
    def setUp(self):
        self.agencia = Agencia.objects.create_user(
            username='agencia-estandar',
            email='estandar@example.test',
            password='A-safe-pass-938!',
            nombre_agencia='Operadora de aventura',
        )
        categoria = Categoria.objects.create(nombre='Aventura')
        self.rafting = Actividad.objects.create(
            nombre='Rafting / Canotaje',
            nivel_riesgo=7,
            categoria=categoria,
            es_turismo_aventura=True,
            norma_tecnica='NTS-AV 010',
            sistema_dificultad='Clase internacional del tramo de río',
            opciones_dificultad=[
                {'value': 'I', 'label': 'Clase I · Fácil'},
                {'value': 'III', 'label': 'Clase III · Intermedio'},
            ],
        )
        call_command('seed_estandar_paquetes', verbosity=0)
        self.client = APIClient()
        self.client.force_authenticate(self.agencia)

    def datos_paquete(self):
        return {
            'activo': True,
            'nombre': 'Río de prueba',
            'descripcion': 'Descenso guiado con ficha técnica.',
            'precio': '150000.00',
            'duracion': '4 horas',
            'capacidad': 8,
            'ubicacion': 'Leticia, Amazonas',
            'actividades': [self.rafting.pk],
            'itinerario': [],
            'incluido': [],
            'modalidades_turismo': ['aventura', 'naturaleza'],
            'clasificacion_actividades': [{
                'actividad_id': self.rafting.pk,
                'nivel': 'III',
                'descripcion': 'Tramo con maniobra activa y reconocimiento previo.',
            }],
            'requisitos_participantes': 'Mayores de 14 años con condición física adecuada.',
            'condiciones_operacion': 'Sujeto al caudal y al pronóstico meteorológico.',
            'medidas_seguridad': 'Inducción, casco, chaleco, guía y plan de respuesta.',
            'informacion_sostenibilidad': 'No dejar residuos y respetar la fauna.',
            'certificacion_aventura': {
                'estado': 'vigente',
                'organismo': 'OEC de prueba',
                'codigo': 'CERT-001',
                'vigente_hasta': '2027-12-31',
            },
        }

    def test_info_estandar_es_publica_y_trazable(self):
        self.client.force_authenticate(None)
        response = self.client.get('/api/estandar-paquetes/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['version'], '2026-10-16')
        self.assertTrue(all(modalidad['description'] for modalidad in response.data['modalidades']))
        normas = {actividad['norma_tecnica'] for actividad in response.data['actividades_reguladas']}
        self.assertIn('NTS-AV 010', normas)
        self.assertTrue(any(fuente['verificada'] for fuente in response.data['fuentes']))

    def test_seed_estandar_persiste_catalogo_completo_y_es_idempotente(self):
        call_command('seed_estandar_paquetes', verbosity=0)

        self.assertEqual(EstandarPaquete.objects.filter(activo=True).count(), 1)
        self.assertEqual(ModalidadTurismo.objects.filter(activa=True).count(), 8)
        self.assertEqual(PrincipioEstandarPaquete.objects.filter(activo=True).count(), 4)
        self.assertEqual(FuenteEstandarPaquete.objects.filter(activa=True).count(), 4)

    def test_api_lee_modalidades_desde_base_de_datos(self):
        ModalidadTurismo.objects.filter(codigo='naturaleza').update(
            nombre='Naturaleza administrada desde DB',
        )

        response = self.client.get('/api/estandar-paquetes/')

        modalidad = next(
            item for item in response.data['modalidades'] if item['value'] == 'naturaleza'
        )
        self.assertEqual(modalidad['label'], 'Naturaleza administrada desde DB')

    def test_tour_aventura_activo_exige_certificacion_vigente(self):
        data = self.datos_paquete()
        data['certificacion_aventura'] = {'estado': 'pendiente'}
        response = self.client.post('/api/createnewpack/', data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('certificacion_aventura', response.data)

    def test_paquete_nuevo_exige_modalidad(self):
        data = self.datos_paquete()
        data['modalidades_turismo'] = []
        response = self.client.post('/api/createnewpack/', data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('modalidades_turismo', response.data)

    def test_guarda_clasificacion_especifica_sin_mezclar_riesgo(self):
        response = self.client.post('/api/createnewpack/', self.datos_paquete(), format='json')
        self.assertEqual(response.status_code, 201, response.data)
        paquete = PaqueteTuristico.objects.get(pk=response.data['id'])
        ficha = paquete.clasificacion_actividades[0]
        self.assertEqual(ficha['sistema'], 'Clase internacional del tramo de río')
        self.assertEqual(ficha['nivel'], 'III')
        self.assertEqual(paquete.actividades.get().nivel_riesgo, 7)
        gestion = self.client.get('/api/pack/')
        self.assertEqual(gestion.status_code, 200)
        self.assertEqual(gestion.data[0]['actividades'], [self.rafting.pk])
        self.assertEqual(gestion.data[0]['modalidades_turismo'], ['aventura', 'naturaleza'])

    def test_listado_de_gestion_devuelve_coordenadas_para_editar(self):
        data = self.datos_paquete()
        data.update({'latitud': '-4.215300', 'longitud': '-69.940600'})
        response = self.client.post('/api/createnewpack/', data, format='json')
        self.assertEqual(response.status_code, 201, response.data)

        gestion = self.client.get('/api/pack/')

        self.assertEqual(gestion.status_code, 200)
        self.assertEqual(gestion.data[0]['ubicacion'], 'Leticia, Amazonas')
        self.assertEqual(str(gestion.data[0]['latitud']), '-4.215300')
        self.assertEqual(str(gestion.data[0]['longitud']), '-69.940600')

    @override_settings(DEBUG=True, CHECKOUT_MODE='demo')
    def test_seed_completa_paquetes_existentes_y_quedan_editables(self):
        antiguo = PaqueteTuristico.objects.create(
            nombre='Aventura en el Río Yavari - Operadora',
            descripcion='Paquete anterior a MEJ-003.',
            precio=Decimal('850000'),
            duracion='3 días',
            capacidad=15,
            ubicacion='Puerto Nariño',
            agencia=self.agencia,
        )
        antiguo.actividades.set([self.rafting])

        call_command('seed_paquetes', '--completar-existentes', verbosity=0)
        antiguo.refresh_from_db()

        self.assertEqual(set(antiguo.modalidades_turismo), {'nautico', 'naturaleza', 'aventura'})
        ficha = antiguo.clasificacion_actividades[0]
        self.assertEqual(ficha['actividad_id'], self.rafting.pk)
        self.assertEqual(ficha['sistema'], 'Clase internacional del tramo de río')
        self.assertIn(ficha['nivel'], {'I', 'III'})
        self.assertEqual(antiguo.certificacion_aventura['estado'], 'vigente')
        self.assertTrue(antiguo.medidas_seguridad)

        respuesta = self.client.put(
            f'/api/updatepack/{antiguo.pk}/', {'nombre': antiguo.nombre}, format='json'
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)

    @override_settings(DEBUG=True, CHECKOUT_MODE='demo')
    def test_seed_completar_no_sobrescribe_paquetes_con_ficha(self):
        data = self.datos_paquete()
        creado = self.client.post('/api/createnewpack/', data, format='json')
        self.assertEqual(creado.status_code, 201, creado.data)

        call_command('seed_paquetes', '--completar-existentes', verbosity=0)

        paquete = PaqueteTuristico.objects.get(pk=creado.data['id'])
        self.assertEqual(paquete.modalidades_turismo, ['aventura', 'naturaleza'])
        self.assertEqual(paquete.certificacion_aventura['codigo'], 'CERT-001')

    def test_editar_un_paquete_con_nombre_repetido_no_exige_cambiarlo(self):
        datos = dict(descripcion='Paquete anterior.', precio='100', duracion='1 día', capacidad=4, ubicacion='Leticia', agencia=self.agencia)
        primero = PaqueteTuristico.objects.create(nombre='Tour repetido', **datos)
        PaqueteTuristico.objects.create(nombre='Tour repetido', **datos)

        sin_cambiar = self.client.put(f'/api/updatepack/{primero.pk}/', {'nombre': 'Tour repetido', 'descripcion': 'Texto nuevo.'}, format='json')
        self.assertEqual(sin_cambiar.status_code, 200, sin_cambiar.data)
        primero.refresh_from_db()
        self.assertEqual(primero.descripcion, 'Texto nuevo.')

    def test_cambiar_el_nombre_a_uno_existente_sigue_rechazandose(self):
        datos = dict(descripcion='Paquete.', precio='100', duracion='1 día', capacidad=4, ubicacion='Leticia', agencia=self.agencia)
        uno = PaqueteTuristico.objects.create(nombre='Tour uno', **datos)
        PaqueteTuristico.objects.create(nombre='Tour dos', **datos)

        respuesta = self.client.put(f'/api/updatepack/{uno.pk}/', {'nombre': 'tour DOS'}, format='json')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('nombre', respuesta.data)

    def test_rechaza_nivel_ajeno_a_la_escala_de_la_actividad(self):
        data = self.datos_paquete()
        data['clasificacion_actividades'][0]['nivel'] = 'alto'
        response = self.client.post('/api/createnewpack/', data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('clasificacion_actividades', response.data)

    def test_acepta_campos_json_desde_formdata_del_frontend(self):
        data = self.datos_paquete()
        for campo in ('modalidades_turismo', 'clasificacion_actividades', 'certificacion_aventura', 'itinerario', 'incluido'):
            data[campo] = json.dumps(data[campo])
        response = self.client.post('/api/createnewpack/', data, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SeedActividadesTests(TransactionTestCase):
    reset_sequences = True

    def test_seed_deja_secuencia_lista_para_nuevas_actividades(self):
        call_command('seed_actividades', verbosity=0)
        maximo_antes = Actividad.objects.order_by('-pk').values_list('pk', flat=True).first()
        categoria = Categoria.objects.first()

        nueva = Actividad.objects.create(
            nombre='Actividad creada después del catálogo',
            nivel_riesgo=1,
            categoria=categoria,
        )

        self.assertGreater(nueva.pk, maximo_antes)

    def test_seed_carga_dificultades_seleccionables_sin_duplicar_actividades(self):
        call_command('seed_actividades', verbosity=0)
        total_antes = Actividad.objects.count()

        call_command('seed_dificultades_actividades', verbosity=0)
        call_command('seed_dificultades_actividades', verbosity=0)

        canopy = Actividad.objects.get(nombre='Canopy / Tirolesa')
        rafting = Actividad.objects.get(nombre='Rafting / Canotaje')
        safari = Actividad.objects.get(nombre='Safaris fotográficos')
        self.assertEqual(Actividad.objects.count(), total_antes)
        self.assertGreaterEqual(len(canopy.opciones_dificultad), 3)
        self.assertEqual(rafting.opciones_dificultad[0]['value'], 'I')
        self.assertEqual(safari.sistema_dificultad, 'Nivel de exigencia del recorrido (referencia interna)')
        self.assertEqual(
            {opcion['value'] for opcion in safari.opciones_dificultad},
            {'baja', 'media', 'alta'},
        )


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class RecorridosGpsTests(TestCase):
    def setUp(self):
        self.agencia = Agencia.objects.create_user(username='agencia-gps', email='gps@example.test', password='A-safe-pass-938!', nombre_agencia='Agencia GPS')
        self.otra = Agencia.objects.create_user(username='otra-gps', email='otra-gps@example.test', password='A-safe-pass-938!', nombre_agencia='Otra GPS')
        self.turista = Turista.objects.create_user(username='tur-gps', email='tur-gps@example.test', password='A-safe-pass-938!', fecha_nacimiento='1990-01-01', numero_identidad='1111111111')
        self.ajeno = Turista.objects.create_user(username='ajeno-gps', email='ajeno-gps@example.test', password='A-safe-pass-938!', fecha_nacimiento='1990-01-01', numero_identidad='2222222222')
        self.paquete = PaqueteTuristico.objects.create(nombre='Ruta', descripcion='Tour', precio='100', duracion='1 día', capacidad=5, ubicacion='Leticia', agencia=self.agencia)
        self.client = APIClient()
        self.client.force_authenticate(self.agencia)
        self.ahora = timezone.now()

    def crear(self, id_cliente=None, cliente=None):
        id_cliente = id_cliente or str(uuid4())
        respuesta = (cliente or self.client).post('/api/recorridos/', {
            'id_cliente': id_cliente, 'paquete': self.paquete.pk, 'nombre': 'Ruta de prueba',
            'iniciado_en': self.ahora.isoformat(),
        }, format='json')
        return id_cliente, respuesta

    def punto(self, secuencia, lat=-4.2153, lng=-69.9406):
        return {'secuencia': secuencia, 'latitud': lat, 'longitud': lng, 'precision_m': 8.5,
                'capturado_en': (self.ahora + timedelta(seconds=secuencia * 10)).isoformat()}

    def subir(self, id_cliente, puntos):
        return self.client.post(f'/api/recorridos/{id_cliente}/puntos/', {'puntos': puntos}, format='json')

    def finalizar(self, id_cliente):
        return self.client.post(f'/api/recorridos/{id_cliente}/finalizar/', {'finalizado_en': (self.ahora + timedelta(hours=1)).isoformat()}, format='json')

    def recorrido_listo(self):
        id_cliente, _ = self.crear()
        self.subir(id_cliente, [self.punto(0), self.punto(1, -4.2200), self.punto(2, -4.2250)])
        self.finalizar(id_cliente)
        return id_cliente

    def reserva(self, fecha=None, estado_venta='Completado', estado_detalle='Confirmado', usuario=None):
        venta = Venta.objects.create(usuario=usuario or self.turista, total='100', estado=estado_venta, estado_pago='Pagado')
        Detalles_Venta.objects.create(venta=venta, producto=None, paquete=self.paquete, cantidad=1, precio_unitario='100', estado=estado_detalle)
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta, fecha=fecha or fecha_de_hoy(), cantidad=1)

    def test_crear_recorrido_es_idempotente(self):
        id_cliente, primera = self.crear()
        _, segunda = self.crear(id_cliente)
        self.assertEqual((primera.status_code, segunda.status_code), (201, 200))
        self.assertEqual(Recorrido.objects.count(), 1)

    def test_no_permite_grabar_en_paquete_ajeno(self):
        cliente = APIClient()
        cliente.force_authenticate(self.otra)
        _, respuesta = self.crear(cliente=cliente)
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(Recorrido.objects.count(), 0)

    def test_otra_agencia_no_puede_reclamar_un_recorrido_existente(self):
        id_cliente, _ = self.crear()
        cliente = APIClient()
        cliente.force_authenticate(self.otra)
        respuesta = cliente.post(f'/api/recorridos/{id_cliente}/puntos/', {'puntos': [self.punto(0)]}, format='json')
        self.assertEqual(respuesta.status_code, 404)

    def test_puntos_reintentados_no_se_duplican(self):
        id_cliente, _ = self.crear()
        self.assertEqual(self.subir(id_cliente, [self.punto(0), self.punto(1)]).data['total'], 2)
        reintento = self.subir(id_cliente, [self.punto(0), self.punto(1), self.punto(2)])
        self.assertEqual(reintento.data['total'], 3)
        self.assertEqual(PuntoRecorrido.objects.filter(recorrido__id_cliente=id_cliente).count(), 3)

    def test_rechaza_coordenadas_fuera_de_rango(self):
        id_cliente, _ = self.crear()
        self.assertEqual(self.subir(id_cliente, [self.punto(0, lat=95)]).status_code, 400)
        self.assertEqual(self.subir(id_cliente, [self.punto(0, lng=-181)]).status_code, 400)

    def test_publicar_exige_finalizar_y_dos_puntos(self):
        id_cliente, _ = self.crear()
        self.assertEqual(self.client.post(f'/api/recorridos/{id_cliente}/publicar/').status_code, 400)
        self.subir(id_cliente, [self.punto(0)])
        self.finalizar(id_cliente)
        self.assertEqual(self.client.post(f'/api/recorridos/{id_cliente}/publicar/').status_code, 400)
        self.subir(id_cliente, [self.punto(1, -4.22)])
        self.assertEqual(self.client.post(f'/api/recorridos/{id_cliente}/publicar/').status_code, 200)

    def test_solo_un_recorrido_publicado_por_paquete(self):
        primero, segundo = self.recorrido_listo(), self.recorrido_listo()
        self.client.post(f'/api/recorridos/{primero}/publicar/')
        self.client.post(f'/api/recorridos/{segundo}/publicar/')
        publicados = list(Recorrido.objects.filter(publicado=True).values_list('id_cliente', flat=True))
        self.assertEqual([str(x) for x in publicados], [segundo])

    def test_recorrido_publicado_no_admite_mas_puntos(self):
        id_cliente = self.recorrido_listo()
        self.client.post(f'/api/recorridos/{id_cliente}/publicar/')
        self.assertEqual(self.subir(id_cliente, [self.punto(9)]).status_code, 409)

    def test_trazado_publico_solo_si_esta_publicado_y_sin_datos_privados(self):
        publico = APIClient()
        self.assertEqual(publico.get(f'/api/paquetes/{self.paquete.pk}/recorrido/').data, {'disponible': False})
        id_cliente, _ = self.crear()
        # Dos puntos casi idénticos al inicio: el trazado público conserva uno.
        self.subir(id_cliente, [self.punto(0), self.punto(1, -4.215301), self.punto(2, -4.2200), self.punto(3, -4.2250)])
        self.finalizar(id_cliente)
        self.client.post(f'/api/recorridos/{id_cliente}/publicar/')
        datos = publico.get(f'/api/paquetes/{self.paquete.pk}/recorrido/').data
        self.assertTrue(datos['disponible'])
        self.assertEqual(len(datos['puntos']), 3)
        self.assertTrue(all(len(par) == 2 for par in datos['puntos']))
        self.assertNotIn('capturado_en', json.dumps(datos, default=str))
        self.assertGreater(datos['distancia_km'], 0)

    def test_eliminar_recorrido_borra_sus_puntos(self):
        id_cliente = self.recorrido_listo()
        respuesta = self.client.delete(f'/api/recorridos/{id_cliente}/')
        self.assertEqual(respuesta.status_code, 204)
        self.assertEqual(Recorrido.objects.count(), 0)
        self.assertEqual(PuntoRecorrido.objects.count(), 0)

    def test_eliminar_recorrido_publicado_retira_el_trazado_publico(self):
        id_cliente = self.recorrido_listo()
        self.client.post(f'/api/recorridos/{id_cliente}/publicar/')
        self.client.delete(f'/api/recorridos/{id_cliente}/')
        self.assertEqual(APIClient().get(f'/api/paquetes/{self.paquete.pk}/recorrido/').data, {'disponible': False})

    def test_no_se_puede_eliminar_el_recorrido_de_otra_agencia(self):
        id_cliente = self.recorrido_listo()
        cliente = APIClient()
        cliente.force_authenticate(self.otra)
        self.assertEqual(cliente.delete(f'/api/recorridos/{id_cliente}/').status_code, 404)
        self.assertEqual(Recorrido.objects.count(), 1)

    def test_eliminar_exige_rol_de_agencia_y_es_404_si_ya_no_existe(self):
        id_cliente = self.recorrido_listo()
        turista = APIClient()
        turista.force_authenticate(self.turista)
        self.assertEqual(turista.delete(f'/api/recorridos/{id_cliente}/').status_code, 403)
        self.assertEqual(APIClient().delete(f'/api/recorridos/{id_cliente}/').status_code, 401)
        self.client.delete(f'/api/recorridos/{id_cliente}/')
        self.assertEqual(self.client.delete(f'/api/recorridos/{id_cliente}/').status_code, 404)

    def ubicar_paquete(self, lat, lng):
        PaqueteTuristico.objects.filter(pk=self.paquete.pk).update(latitud=lat, longitud=lng)

    def test_publicar_rechaza_un_recorrido_lejos_de_la_ubicacion_del_paquete(self):
        self.ubicar_paquete('-3.000000', '-70.000000')  # ~140 km de los puntos grabados
        id_cliente = self.recorrido_listo()
        respuesta = self.client.post(f'/api/recorridos/{id_cliente}/publicar/')
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'lejos_del_paquete')
        self.assertIn('km', respuesta.data['detail'])
        self.assertGreater(respuesta.data['distancia_m'], 100000)
        self.assertFalse(Recorrido.objects.get(id_cliente=id_cliente).publicado)

    def test_publicar_acepta_un_recorrido_que_pasa_cerca_del_paquete(self):
        self.ubicar_paquete('-4.220500', '-69.940600')  # a ~50 m del segundo punto
        id_cliente = self.recorrido_listo()
        self.assertEqual(self.client.post(f'/api/recorridos/{id_cliente}/publicar/').status_code, 200)

    def test_publicar_no_valida_distancia_si_el_paquete_no_tiene_ubicacion(self):
        id_cliente = self.recorrido_listo()
        self.assertEqual(self.client.post(f'/api/recorridos/{id_cliente}/publicar/').status_code, 200)

    def test_listado_informa_si_el_recorrido_coincide_con_el_paquete(self):
        self.ubicar_paquete('-4.220500', '-69.940600')
        cerca = self.recorrido_listo()
        self.ubicar_paquete('-3.000000', '-70.000000')
        lejos_datos = {str(item['id_cliente']): item for item in self.client.get('/api/recorridos/').data}
        self.assertFalse(lejos_datos[cerca]['coincide_con_paquete'])
        self.ubicar_paquete('-4.220500', '-69.940600')
        cerca_datos = {str(item['id_cliente']): item for item in self.client.get('/api/recorridos/').data}
        self.assertTrue(cerca_datos[cerca]['coincide_con_paquete'])
        self.assertLess(cerca_datos[cerca]['distancia_paquete_m'], 100)
        self.assertEqual(cerca_datos[cerca]['limite_m'], 3000)

    def test_despublicar_retira_el_trazado(self):
        id_cliente = self.recorrido_listo()
        self.client.post(f'/api/recorridos/{id_cliente}/publicar/')
        self.client.delete(f'/api/recorridos/{id_cliente}/publicar/')
        self.assertEqual(APIClient().get(f'/api/paquetes/{self.paquete.pk}/recorrido/').data, {'disponible': False})

    def test_turista_habilitado_solo_el_dia_de_realizacion(self):
        self.reserva()
        cliente = APIClient()
        cliente.force_authenticate(self.turista)
        habilitados = cliente.get('/api/turista/recorridos-habilitados/').data
        self.assertEqual([h['paquete'] for h in habilitados], [self.paquete.pk])
        self.assertEqual(cliente.get(f'/api/turista/paquetes/{self.paquete.pk}/recorrido/').status_code, 200)

    def test_turista_sin_compra_valida_o_fuera_de_fecha_no_accede(self):
        cliente = APIClient()
        cliente.force_authenticate(self.turista)
        url = f'/api/turista/paquetes/{self.paquete.pk}/recorrido/'
        self.assertEqual(cliente.get(url).status_code, 403)
        self.reserva(fecha=fecha_de_hoy() + timedelta(days=1))
        self.assertEqual(cliente.get(url).status_code, 403)
        self.reserva(estado_venta='Pendiente')
        self.assertEqual(cliente.get(url).status_code, 403)
        self.reserva(estado_detalle='Cancelado')
        self.assertEqual(cliente.get(url).status_code, 403)
        self.assertEqual(cliente.get('/api/turista/recorridos-habilitados/').data, [])

    def test_turista_recibe_el_punto_de_encuentro_aunque_no_haya_recorrido(self):
        self.ubicar_paquete('-4.215300', '-69.940600')
        self.reserva()
        cliente = APIClient()
        cliente.force_authenticate(self.turista)
        datos = cliente.get(f'/api/turista/paquetes/{self.paquete.pk}/recorrido/').data
        self.assertFalse(datos['disponible'])
        self.assertEqual(datos['ubicacion_paquete']['latitud'], -4.2153)
        self.assertEqual(datos['ubicacion_paquete']['longitud'], -69.9406)
        self.assertEqual(datos['ubicacion_paquete']['lugar'], 'Leticia')

    def test_turista_sin_ubicacion_del_paquete_recibe_none(self):
        self.reserva()
        cliente = APIClient()
        cliente.force_authenticate(self.turista)
        self.assertIsNone(cliente.get(f'/api/turista/paquetes/{self.paquete.pk}/recorrido/').data['ubicacion_paquete'])

    def test_reserva_de_hoy_no_pasa_a_realizado_por_la_noche_en_colombia(self):
        # A las 03:00 UTC todavía es la noche del día anterior en Bogotá (22:00): la experiencia de ese día no terminó.
        # El día de la reserva es «ayer» según el UTC real pero «hoy» en Colombia, así que la prueba solo pasa
        # si el servidor usa la fecha de Colombia y no la del reloj UTC.
        hoy_utc = timezone.now().date()
        ahora = timezone.datetime(hoy_utc.year, hoy_utc.month, hoy_utc.day, 3, 0, tzinfo=dt_timezone.utc)
        self.reserva(fecha=hoy_utc - timedelta(days=1))
        cliente = APIClient()
        cliente.force_authenticate(self.turista)
        with patch('autenticacion.vistas_recorridos.timezone.now', return_value=ahora):
            reservas = cliente.get('/api/mis-reservas/').data
            acceso = cliente.get(f'/api/turista/paquetes/{self.paquete.pk}/recorrido/')
        self.assertEqual([r['estado'] for r in reservas], ['Confirmado'])
        self.assertEqual(Detalles_Venta.objects.get(paquete=self.paquete.pk).estado, 'Confirmado')
        self.assertEqual(acceso.status_code, 200)

    def test_mis_reservas_incluye_la_ubicacion_del_paquete_para_uso_sin_conexion(self):
        self.ubicar_paquete('-4.215300', '-69.940600')
        self.reserva()
        cliente = APIClient()
        cliente.force_authenticate(self.turista)
        reserva = cliente.get('/api/mis-reservas/').data[0]
        self.assertEqual((reserva['latitud'], reserva['longitud']), (-4.2153, -69.9406))
        self.assertEqual(reserva['paquete_id'], self.paquete.pk)
        self.assertEqual(reserva['fecha_actividad'], str(fecha_de_hoy()))

    def test_compra_de_otro_turista_no_habilita(self):
        self.reserva(usuario=self.ajeno)
        cliente = APIClient()
        cliente.force_authenticate(self.turista)
        self.assertEqual(cliente.get(f'/api/turista/paquetes/{self.paquete.pk}/recorrido/').status_code, 403)

    def test_agencia_no_usa_las_vistas_del_turista(self):
        self.assertEqual(self.client.get(f'/api/turista/paquetes/{self.paquete.pk}/recorrido/').status_code, 403)
        self.assertEqual(self.client.get('/api/turista/recorridos-habilitados/').status_code, 403)

    def test_la_fecha_de_hoy_usa_la_zona_horaria_de_colombia(self):
        # 03:00 UTC del 29 de octubre son las 22:00 del 28 en Bogotá.
        with patch('autenticacion.vistas_recorridos.timezone.now', return_value=timezone.datetime(2026, 10, 29, 3, 0, tzinfo=dt_timezone.utc)):
            self.assertEqual(str(fecha_de_hoy()), '2026-10-28')



@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class GrupoRecorridoTests(TestCase):
    """Las personas con reserva confirmada para hoy se ven entre sí, solo si lo deciden."""
    def setUp(self):
        agencia = Agencia.objects.create_user(username='ag-grupo', email='ag-grupo@example.test', password='A-safe-pass-938!', nombre_agencia='Agencia Grupo')
        self.paquete = PaqueteTuristico.objects.create(nombre='Ruta', descripcion='Tour', precio='100', duracion='1 día', capacidad=9, ubicacion='Leticia', agencia=agencia)
        self.otro_paquete = PaqueteTuristico.objects.create(nombre='Otra ruta', descripcion='Tour', precio='100', duracion='1 día', capacidad=9, ubicacion='Leticia', agencia=agencia)
        self.ana = self.turista('ana', 'Ana', 'Pérez', '1')
        self.luis = self.turista('luis', 'Luis', 'Gómez', '2')
        self.sin_reserva = self.turista('sinreserva', 'Eva', 'Ríos', '3')
        for usuario in (self.ana, self.luis):
            self.reservar(usuario, self.paquete)

    def turista(self, usuario, nombre, apellido, documento):
        return Turista.objects.create_user(
            username=usuario, email=f'{usuario}@example.test', password='A-safe-pass-938!', first_name=nombre,
            last_name=apellido, fecha_nacimiento='1990-01-01', numero_identidad=documento * 10,
        )

    def reservar(self, usuario, paquete):
        venta = Venta.objects.create(usuario=usuario, total='100', estado='Completado', estado_pago='Pagado')
        Detalles_Venta.objects.create(venta=venta, producto=None, paquete=paquete, cantidad=1, precio_unitario='100', estado='Confirmado')
        ReservaFecha.objects.create(paquete=paquete, venta=venta, fecha=fecha_de_hoy(), cantidad=1)

    def cliente(self, usuario):
        cliente = APIClient()
        cliente.force_authenticate(usuario)
        return cliente

    def compartir(self, usuario, lat=-4.2153, lng=-69.9406, paquete=None):
        return self.cliente(usuario).post(
            f'/api/turista/paquetes/{(paquete or self.paquete).pk}/grupo/',
            {'latitud': lat, 'longitud': lng, 'precision_m': 6}, format='json')

    def test_sin_reserva_para_hoy_no_se_puede_compartir(self):
        self.assertEqual(self.compartir(self.sin_reserva).status_code, 403)
        self.assertEqual(UbicacionCompartida.objects.count(), 0)

    def test_dos_personas_se_ven_solo_cuando_ambas_comparten(self):
        self.assertEqual(self.compartir(self.ana).json()['personas'], [])
        respuesta = self.compartir(self.luis).json()
        self.assertEqual([p['id'] for p in respuesta['personas']], [self.ana.pk])
        self.assertEqual(respuesta['personas'][0]['nombre'], 'Ana P.')
        # Ana vuelve a consultar y ya ve a Luis; nunca se ve a sí misma.
        UbicacionCompartida.objects.filter(usuario=self.ana).update(actualizado_en=timezone.now() - timedelta(seconds=10))
        self.assertEqual([p['id'] for p in self.compartir(self.ana).json()['personas']], [self.luis.pk])

    def test_no_expone_datos_privados(self):
        self.compartir(self.ana)
        persona = self.compartir(self.luis).json()['personas'][0]
        self.assertEqual(set(persona), {'id', 'nombre', 'foto', 'latitud', 'longitud', 'precision_m', 'hace_segundos'})

    def test_una_posicion_antigua_deja_de_mostrarse(self):
        self.compartir(self.ana)
        with patch('autenticacion.vistas_recorridos.timezone.now', return_value=timezone.now() + timedelta(minutes=6)):
            self.assertEqual(self.compartir(self.luis).json()['personas'], [])

    def test_no_se_ve_a_quien_va_a_otro_paquete(self):
        self.reservar(self.ana, self.otro_paquete)
        self.compartir(self.ana, paquete=self.otro_paquete)
        self.assertEqual(self.compartir(self.luis).json()['personas'], [])

    def test_dejar_de_compartir_me_oculta(self):
        self.compartir(self.ana)
        respuesta = self.cliente(self.ana).delete(f'/api/turista/paquetes/{self.paquete.pk}/grupo/')
        self.assertEqual(respuesta.status_code, 204)
        self.assertEqual(self.compartir(self.luis).json()['personas'], [])

    def test_las_posiciones_de_dias_anteriores_se_borran(self):
        UbicacionCompartida.objects.create(
            usuario=self.ana, paquete=self.paquete, fecha=fecha_de_hoy() - timedelta(days=1),
            latitud='-4.2', longitud='-69.9', actualizado_en=timezone.now() - timedelta(days=1))
        self.compartir(self.luis)
        self.assertFalse(UbicacionCompartida.objects.filter(fecha__lt=fecha_de_hoy()).exists())

    def test_coordenadas_invalidas_se_rechazan(self):
        self.assertEqual(self.compartir(self.ana, lat=123).status_code, 400)

    def test_agencia_no_puede_compartir(self):
        respuesta = self.cliente(self.paquete.agencia).post(
            f'/api/turista/paquetes/{self.paquete.pk}/grupo/', {'latitud': -4.2, 'longitud': -69.9}, format='json')
        self.assertEqual(respuesta.status_code, 403)

    def test_perfil_solo_de_quien_comparte_en_mi_paquete(self):
        url = f'/api/turista/grupo/viajeros/{self.ana.pk}/'
        # Ana aún no comparte: no se distingue de que no exista.
        self.assertEqual(self.cliente(self.luis).get(url).status_code, 404)
        self.compartir(self.ana)
        respuesta = self.cliente(self.luis).get(url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.json()), {'id', 'nombre', 'foto', 'portada', 'miembro_desde', 'viaja_en'})
        self.assertNotIn('ana@example.test', json.dumps(respuesta.json()))
        # Quien no tiene reserva en ese paquete no puede verlo.
        self.assertEqual(self.cliente(self.sin_reserva).get(url).status_code, 404)
        # Tampoco el propio perfil por esta vía.
        self.assertEqual(self.cliente(self.ana).get(url).status_code, 404)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class ImagenesPerfilTests(TestCase):
    """Foto de perfil y portada: agregar, reemplazar y eliminar solo en la cuenta propia."""
    def setUp(self):
        # Las URL de Cloudinary exigen un nombre de nube; en CI no hay credenciales, así que se usa uno ficticio.
        anterior = cloudinary.config().cloud_name
        cloudinary.config(cloud_name='nube-de-prueba')
        self.addCleanup(lambda: cloudinary.config(cloud_name=anterior))
        self.turista = Turista.objects.create_user(username='img-tur', email='img-tur@example.test', password='A-safe-pass-938!', fecha_nacimiento='1990-01-01', numero_identidad='5555555555')
        self.agencia = Agencia.objects.create_user(username='img-ag', email='img-ag@example.test', password='A-safe-pass-938!', nombre_agencia='Agencia Img')
        self.contador = 0

    def cliente(self, usuario):
        cliente = APIClient()
        cliente.force_authenticate(usuario)
        return cliente

    def imagen(self, tipo='image/png', tamano=100, bytes_crudos=None):
        if bytes_crudos is not None:
            contenido = bytes_crudos
        elif tipo == 'image/png' and tamano <= 20 * 1024 * 1024:
            contenido = _png_bytes()
        else:
            contenido = b'x' * tamano
        return SimpleUploadedFile('foto.png', contenido, content_type=tipo)

    def subir(self, usuario, tipo='perfil', archivo=None, campo='foto'):
        def falso_upload(*args, **kwargs):
            self.contador += 1
            return CloudinaryResource(public_id=f'prueba/{self.contador}', version='1', format='png', type='upload', resource_type='image')
        with patch('cloudinary.uploader.upload_resource', side_effect=falso_upload), patch('cloudinary.uploader.destroy') as borrar:
            respuesta = self.cliente(usuario).post(f'/api/perfil/foto/?tipo={tipo}', {campo: archivo or self.imagen()}, format='multipart')
        return respuesta, borrar

    def test_agrega_foto_y_portada_del_turista(self):
        for tipo, campo in (('perfil', 'foto_perfil'), ('portada', 'foto_portada')):
            respuesta, _ = self.subir(self.turista, tipo)
            self.assertEqual(respuesta.status_code, 200)
            self.turista.refresh_from_db()
            self.assertTrue(getattr(self.turista, campo))
            self.assertEqual(respuesta.json()['foto_url'], getattr(self.turista, campo).url)
        perfil = self.cliente(self.turista).get('/api/perfil/').json()
        self.assertTrue(perfil['foto_url'] and perfil['foto_portada_url'])

    def test_reemplazar_borra_la_imagen_anterior(self):
        self.subir(self.turista, 'portada')
        _, borrar = self.subir(self.turista, 'portada')
        borrar.assert_called_once()
        self.assertEqual(borrar.call_args.args[0], 'prueba/1')

    def test_eliminar_quita_la_imagen_y_la_borra_de_cloudinary(self):
        self.subir(self.turista, 'portada')
        self.subir(self.turista, 'perfil')
        with patch('cloudinary.uploader.destroy') as borrar:
            respuesta = self.cliente(self.turista).delete('/api/perfil/foto/?tipo=portada')
        self.assertEqual((respuesta.status_code, respuesta.json()), (200, {'foto_url': None}))
        borrar.assert_called_once()
        self.turista.refresh_from_db()
        self.assertFalse(self.turista.foto_portada)
        self.assertTrue(self.turista.foto_perfil)  # la otra imagen no se toca

    def test_eliminar_sin_imagen_no_falla(self):
        with patch('cloudinary.uploader.destroy') as borrar:
            respuesta = self.cliente(self.turista).delete('/api/perfil/foto/?tipo=perfil')
        self.assertEqual(respuesta.status_code, 200)
        borrar.assert_not_called()

    def test_si_cloudinary_falla_al_borrar_la_imagen_igual_se_quita(self):
        self.subir(self.turista, 'perfil')
        with patch('cloudinary.uploader.destroy', side_effect=RuntimeError('sin red')):
            respuesta = self.cliente(self.turista).delete('/api/perfil/foto/?tipo=perfil')
        self.assertEqual(respuesta.status_code, 200)
        self.turista.refresh_from_db()
        self.assertFalse(self.turista.foto_perfil)

    def test_rechaza_archivos_que_no_son_imagen_o_pesan_demasiado(self):
        self.assertEqual(self.subir(self.turista, archivo=self.imagen('application/pdf'))[0].status_code, 400)
        self.assertEqual(self.subir(self.turista, archivo=self.imagen('image/svg+xml'))[0].status_code, 400)
        self.assertEqual(self.subir(self.turista, archivo=self.imagen('image/png', bytes_crudos=b'%PDF-1.4\nfalso'))[0].status_code, 400)
        self.assertEqual(self.subir(self.turista, archivo=self.imagen(tamano=20 * 1024 * 1024 + 1))[0].status_code, 400)
        self.turista.refresh_from_db()
        self.assertFalse(self.turista.foto_perfil)

    def test_tipo_desconocido_se_rechaza(self):
        self.assertEqual(self.subir(self.turista, 'otra')[0].status_code, 400)
        self.assertEqual(self.cliente(self.turista).delete('/api/perfil/foto/?tipo=otra').status_code, 400)

    def test_la_agencia_usa_logotipo_y_portada(self):
        self.assertEqual(self.subir(self.agencia, 'perfil')[0].status_code, 200)
        self.assertEqual(self.subir(self.agencia, 'portada')[0].status_code, 200)
        self.agencia.refresh_from_db()
        self.assertTrue(self.agencia.logotipo and self.agencia.foto_portada)
        with patch('cloudinary.uploader.destroy'):
            self.assertEqual(self.cliente(self.agencia).delete('/api/perfil/foto/?tipo=perfil').status_code, 200)
        self.agencia.refresh_from_db()
        self.assertFalse(self.agencia.logotipo)

    def test_exige_sesion(self):
        self.assertEqual(APIClient().delete('/api/perfil/foto/?tipo=perfil').status_code, 401)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DataIntegrityAndReportsTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def test_detalles_venta_foreign_keys_select_related_and_un_solo_tipo(self):
        venta = Venta.objects.create(usuario=self.turista, total='300.75', estado='Completado', estado_pago='Pagado')
        Detalles_Venta.objects.create(
            venta=venta, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario='100.25', estado='Entregado',
        )
        Detalles_Venta.objects.create(
            venta=venta, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario='200.50', estado='Confirmado',
        )

        with self.assertNumQueries(1):
            detalles = list(
                Detalles_Venta.objects.filter(venta=venta)
                .select_related('venta', 'producto', 'producto__proveedor', 'paquete', 'paquete__agencia')
                .order_by('pk')
            )
            self.assertEqual(detalles[0].producto.nombre, 'Botas')
            self.assertEqual(detalles[0].producto.proveedor.nombre_empresa, 'Proveedor')
            self.assertIsNone(detalles[0].paquete)
            self.assertEqual(detalles[1].paquete.nombre, 'Selva')
            self.assertEqual(detalles[1].paquete.agencia.nombre_agencia, 'Agencia')
            self.assertIsNone(detalles[1].producto)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Detalles_Venta.objects.create(
                venta=venta, producto=self.producto, paquete=self.paquete,
                cantidad=1, precio_unitario='100.00', estado='Pendiente de Empaque',
            )

    def test_check_constraints_reject_negative_or_invalid_values(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Productos.objects.create(
                nombre='Stock Neg', sku='SN-1', stock=-1, precio=Decimal('10.00'),
                disponible=True, categorias=self.producto.categorias, proveedor=self.proveedor,
            )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Productos.objects.create(
                nombre='Precio Neg', sku='PN-1', stock=1, precio=Decimal('-0.01'),
                disponible=True, categorias=self.producto.categorias, proveedor=self.proveedor,
            )
        gratis = Productos.objects.create(
            nombre='Muestra', sku='MU-1', stock=0, precio=Decimal('0.00'),
            disponible=True, categorias=self.producto.categorias, proveedor=self.proveedor,
        )
        self.assertEqual(gratis.stock, 0)

        with self.assertRaises(IntegrityError), transaction.atomic():
            PaqueteTuristico.objects.create(
                nombre='Tour Neg', descripcion='Desc', precio=Decimal('-1.00'),
                duracion='1 día', capacidad=2, ubicacion='Leticia', agencia=self.agencia,
            )
        with self.assertRaises(IntegrityError), transaction.atomic():
            PaqueteTuristico.objects.create(
                nombre='Tour Sin Cupo', descripcion='Desc', precio=Decimal('10.00'),
                duracion='1 día', capacidad=0, ubicacion='Leticia', agencia=self.agencia,
            )

        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Items.objects.create(carrito=carrito, producto=self.producto, cantidad=0, precio=Decimal('10.00'))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Items.objects.create(carrito=carrito, producto=self.producto, cantidad=1, precio=Decimal('-1.00'))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Items.objects.create(carrito=carrito, producto=None, paquetes=None, cantidad=1, precio=Decimal('10.00'))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Items.objects.create(carrito=carrito, producto=self.producto, paquetes=self.paquete, cantidad=1, precio=Decimal('10.00'))

        with self.assertRaises(IntegrityError), transaction.atomic():
            Venta.objects.create(usuario=self.turista, total=Decimal('-1.00'), estado='Pendiente', estado_pago='Pendiente')

        venta = Venta.objects.create(usuario=self.turista, total=Decimal('100.00'), estado='Pendiente', estado_pago='Pendiente')
        for bad_qty in (0, -1):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Detalles_Venta.objects.create(
                    venta=venta, producto=self.producto, paquete=None,
                    cantidad=bad_qty, precio_unitario=Decimal('10.00'), estado='Pendiente de Pago',
                )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Detalles_Venta.objects.create(
                venta=venta, producto=self.producto, paquete=None,
                cantidad=1, precio_unitario=Decimal('-0.01'), estado='Pendiente de Pago',
            )

        with self.assertRaises(IntegrityError), transaction.atomic():
            ReservaFecha.objects.create(paquete=self.paquete, venta=venta, fecha=timezone.localdate(), cantidad=0)

        detalle_paq = Detalles_Venta.objects.create(
            venta=venta, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario=Decimal('200.50'), estado='Realizado',
        )
        for bad_score in (0, 6):
            with self.assertRaises(IntegrityError), transaction.atomic():
                ExperienciaCalificacion.objects.create(detalle_venta=detalle_paq, puntuacion=bad_score)

        for bad_amount in (Decimal('-1.00'), Decimal('0.00')):
            with self.assertRaises(IntegrityError), transaction.atomic():
                SolicitudRetiro.objects.create(
                    usuario=self.proveedor, monto=bad_amount, metodo='nequi', referencia=f'RET-{uuid4()}',
                )

    def test_unique_constraints_favoritos_y_calificacion(self):
        Favoritos.objects.create(usuario=self.turista, producto=self.producto, paquetes=None)
        Favoritos.objects.create(usuario=self.turista, producto=None, paquetes=self.paquete)
        self.assertEqual(Favoritos.objects.filter(usuario=self.turista).count(), 2)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Favoritos.objects.create(usuario=self.turista, producto=self.producto, paquetes=None)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Favoritos.objects.create(usuario=self.turista, producto=None, paquetes=self.paquete)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Favoritos.objects.create(usuario=self.turista, producto=None, paquetes=None)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Favoritos.objects.create(usuario=self.turista, producto=self.producto, paquetes=self.paquete)

        venta = Venta.objects.create(usuario=self.turista, total=Decimal('200.50'), estado='Completado', estado_pago='Pagado')
        detalle = Detalles_Venta.objects.create(
            venta=venta, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario=Decimal('200.50'), estado='Realizado',
        )
        ExperienciaCalificacion.objects.create(detalle_venta=detalle, puntuacion=5, comentario='Excelente')
        with self.assertRaises(IntegrityError), transaction.atomic():
            ExperienciaCalificacion.objects.create(detalle_venta=detalle, puntuacion=4, comentario='Duplicado')

    def test_on_delete_protect_preserves_financial_and_catalog_history(self):
        venta = Venta.objects.create(usuario=self.turista, total=Decimal('300.75'), estado='Completado', estado_pago='Pagado')
        Detalles_Venta.objects.create(
            venta=venta, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario=Decimal('100.25'), estado='Entregado',
        )
        Detalles_Venta.objects.create(
            venta=venta, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario=Decimal('200.50'), estado='Confirmado',
        )
        SolicitudRetiro.objects.create(
            usuario=self.proveedor, monto=Decimal('50.00'), metodo='nequi', referencia=f'RET-{uuid4()}',
        )

        with self.assertRaises(ProtectedError):
            self.turista.delete()
        with self.assertRaises(ProtectedError):
            self.proveedor.delete()
        with self.assertRaises(ProtectedError):
            self.agencia.delete()
        with self.assertRaises(ProtectedError):
            self.producto.delete()
        with self.assertRaises(ProtectedError):
            self.paquete.delete()

    def test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml(self):
        prod = Productos.objects.create(
            nombre='Café & Miel <Especial> >200g',
            sku='CM-1',
            stock=10,
            precio=Decimal('50.00'),
            disponible=True,
            categorias=self.producto.categorias,
            proveedor=self.proveedor,
            tipo_catalogo='agencias',
        )
        comprador = Agencia.objects.create_user(
            username='ag-comprador',
            email='comprador@example.test',
            password='A-safe-pass-938!',
            nombre_agencia='Tours & Ríos <Amazonas>',
            nit='900123456',
        )
        venta = Venta.objects.create(
            usuario=comprador, total=Decimal('100.00'), estado='Completado', estado_pago='Pagado',
        )
        detalle = Detalles_Venta.objects.create(
            venta=venta, producto=prod, paquete=None,
            cantidad=2, precio_unitario=Decimal('50.00'), estado='Pendiente de Empaque',
        )

        self.client.force_authenticate(self.proveedor)
        url = '/api/proveedor/gestion-logistica/exportar/'
        mes_venta = timezone.localtime(venta.fecha).strftime('%Y-%m')
        fecha_venta = str(timezone.localdate(venta.fecha))

        resp_xls_ids = self.client.post(url, {'detalles_ids': [detalle.pk], 'formato': 'XLS'}, format='json')
        self.assertEqual(resp_xls_ids.status_code, 200)
        self.assertEqual(resp_xls_ids['Content-Type'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.assertTrue(resp_xls_ids.content.startswith(b'PK'))

        resp_xls_mes = self.client.post(url, {'paquete_id': prod.pk, 'mes': mes_venta, 'formato': 'XLS'}, format='json')
        self.assertEqual(resp_xls_mes.status_code, 200)

        resp_xls_fecha = self.client.post(url, {'paquete_id': prod.pk, 'fecha': fecha_venta, 'formato': 'XLS'}, format='json')
        self.assertEqual(resp_xls_fecha.status_code, 200)

        resp_pdf_ids = self.client.post(url, {'detalles_ids': [detalle.pk], 'formato': 'PDF'}, format='json')
        self.assertEqual(resp_pdf_ids.status_code, 200)
        self.assertEqual(resp_pdf_ids['Content-Type'], 'application/pdf')
        self.assertTrue(resp_pdf_ids.content.startswith(b'%PDF'))

        resp_pdf_mes = self.client.post(url, {'paquete_id': prod.pk, 'mes': mes_venta, 'formato': 'PDF'}, format='json')
        self.assertEqual(resp_pdf_mes.status_code, 200)
        self.assertEqual(resp_pdf_mes['Content-Type'], 'application/pdf')
        self.assertTrue(resp_pdf_mes.content.startswith(b'%PDF'))

        resp_csv = self.client.post(url, {'detalles_ids': [detalle.pk], 'formato': 'CSV'}, format='json')
        self.assertEqual(resp_csv.status_code, 200)
        self.assertIn('text/csv', resp_csv['Content-Type'])
        csv_text = resp_csv.content.decode('utf-8-sig')
        self.assertIn(prod.nombre, csv_text)
        self.assertIn(comprador.nombre_agencia, csv_text)


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class OperationalPaymentFilterTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()
        self.hoy = fecha_de_hoy()
        self.f_futura = self.hoy + timedelta(days=10)

        # 1. Venta PAGADA activa (1 producto + 1 tour para hoy)
        self.v_pagada = Venta.objects.create(
            usuario=self.turista,
            total=Decimal('300.75'),
            estado='Completado',
            estado_pago='Pagado',
            envio_nombre='Turista Pagado',
            envio_telefono='3001112233',
            envio_direccion='Calle Real 1',
            envio_ciudad='Leticia',
        )
        self.det_prod_pagado = Detalles_Venta.objects.create(
            venta=self.v_pagada, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario=Decimal('100.25'), estado='Pendiente de Empaque',
        )
        self.det_paq_pagado = Detalles_Venta.objects.create(
            venta=self.v_pagada, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario=Decimal('200.50'), estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=self.v_pagada, fecha=self.hoy, cantidad=1)
        ExperienciaCalificacion.objects.create(detalle_venta=self.det_paq_pagado, puntuacion=5, comentario='Excelente')

        # 2. Venta PENDIENTE (no pagada, con hold activo en ReservaFecha)
        self.v_pendiente = Venta.objects.create(
            usuario=self.turista,
            total=Decimal('300.75'),
            estado='Pendiente',
            estado_pago='Pendiente',
            vence_en=timezone.now() + timedelta(minutes=20),
        )
        self.det_prod_pendiente = Detalles_Venta.objects.create(
            venta=self.v_pendiente, producto=self.producto, paquete=None,
            cantidad=2, precio_unitario=Decimal('100.25'), estado='Pendiente de Pago',
        )
        self.det_paq_pendiente = Detalles_Venta.objects.create(
            venta=self.v_pendiente, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario=Decimal('200.50'), estado='Pendiente de Pago',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=self.v_pendiente, fecha=self.f_futura, cantidad=1)

        # 3. Venta FALLIDA / CANCELADA
        self.v_fallida = Venta.objects.create(
            usuario=self.turista, total=Decimal('300.75'), estado='Cancelado', estado_pago='Fallido',
        )
        self.det_prod_fallido = Detalles_Venta.objects.create(
            venta=self.v_fallida, producto=self.producto, paquete=None,
            cantidad=3, precio_unitario=Decimal('100.25'), estado='Cancelado',
        )
        self.det_paq_fallido = Detalles_Venta.objects.create(
            venta=self.v_fallida, producto=None, paquete=self.paquete,
            cantidad=2, precio_unitario=Decimal('200.50'), estado='Cancelado',
        )

        # 4. Venta SIMULADA (demo/sandbox)
        self.v_simulada = Venta.objects.create(
            usuario=self.turista, total=Decimal('300.75'), estado='Completado', estado_pago='Simulado',
        )
        self.det_prod_simulado = Detalles_Venta.objects.create(
            venta=self.v_simulada, producto=self.producto, paquete=None,
            cantidad=4, precio_unitario=Decimal('100.25'), estado='Pendiente de Empaque',
        )
        self.det_paq_simulado = Detalles_Venta.objects.create(
            venta=self.v_simulada, producto=None, paquete=self.paquete,
            cantidad=2, precio_unitario=Decimal('200.50'), estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=self.v_simulada, fecha=self.f_futura, cantidad=2)
        ExperienciaCalificacion.objects.create(detalle_venta=self.det_paq_simulado, puntuacion=1, comentario='Demo')

        # 5. Venta LEGACY (Completado / Confirmado pero estado_pago='Pendiente')
        self.v_legacy = Venta.objects.create(
            usuario=self.turista, total=Decimal('200.50'), estado='Completado', estado_pago='Pendiente',
        )
        self.det_paq_legacy = Detalles_Venta.objects.create(
            venta=self.v_legacy, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario=Decimal('200.50'), estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=self.v_legacy, fecha=self.hoy, cantidad=1)

        # 6. Venta REEMBOLSADA
        self.v_reembolsada = Venta.objects.create(
            usuario=self.turista, total=Decimal('100.25'), estado='Cancelado', estado_pago='Reembolsado',
        )
        self.det_prod_reemb = Detalles_Venta.objects.create(
            venta=self.v_reembolsada, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario=Decimal('100.25'), estado='Reembolsado',
        )

    def test_dashboard_kpis_only_counts_paid_non_cancelled(self):
        ahora_local = timezone.localtime()
        params = f'?month={ahora_local.month}&year={ahora_local.year}'

        self.client.force_authenticate(self.agencia)
        ag_kpis = self.client.get(f'/api/dashboard/stats/{params}')
        self.assertEqual(ag_kpis.status_code, 200)
        kpis_ag = {k['title']: k for k in ag_kpis.data['kpis']}
        self.assertEqual(kpis_ag['Ingresos Totales']['value'], '$200')
        self.assertEqual(kpis_ag['Tours Vendidos']['value'], '1')
        self.assertEqual(kpis_ag['Satisfacción Promedio']['value'], '5.0 ★')
        self.assertIn('1 reseñas', kpis_ag['Satisfacción Promedio']['trend'])

        self.client.force_authenticate(self.proveedor)
        pr_kpis = self.client.get(f'/api/dashboard/stats/{params}')
        self.assertEqual(pr_kpis.status_code, 200)
        kpis_pr = {k['title']: k for k in pr_kpis.data['kpis']}
        self.assertEqual(kpis_pr['Total Productos Vendidos']['value'], '1')
        self.assertEqual(kpis_pr['Ingresos Totales']['value'], '$100')
        self.assertEqual(kpis_pr['Total Clientes']['value'], '1')

    def test_buyer_and_logistics_views_only_expose_paid_orders(self):
        self.client.force_authenticate(self.turista)
        reservas = self.client.get('/api/mis-reservas/')
        self.assertEqual(reservas.status_code, 200)
        self.assertEqual([r['venta_id'] for r in reservas.data], [self.v_pagada.pk])

        productos = self.client.get('/api/mis-productos/')
        self.assertEqual(productos.status_code, 200)
        self.assertEqual([p['id_detalle'] for p in productos.data], [self.det_prod_pagado.pk])

        self.client.force_authenticate(self.agencia)
        log_ag = self.client.get('/api/agencia/gestion-logistica/')
        self.assertEqual(log_ag.status_code, 200)
        self.assertEqual(len(log_ag.data['reservasAgrupadas']), 1)
        self.assertEqual(log_ag.data['reservasAgrupadas'][0]['totalReservas'], 1)
        self.assertEqual(log_ag.data['rechazadosAgrupados'], [])
        self.assertEqual(log_ag.data['cancelaciones'], [])

        self.client.force_authenticate(self.proveedor)
        log_pr = self.client.get('/api/proveedor/gestion-logistica/')
        self.assertEqual(log_pr.status_code, 200)
        self.assertEqual(len(log_pr.data['reservasAgrupadas']), 1)
        self.assertEqual(log_pr.data['reservasAgrupadas'][0]['totalReservas'], 1)
        self.assertEqual(log_pr.data['rechazadosAgrupados'], [])

    def test_reports_exclude_unpaid_simulated_and_cancelled_orders(self):
        self.client.force_authenticate(self.agencia)
        # Fecha futura solo tiene Pendiente y Simulado -> 404
        resp_fut = self.client.post(
            '/api/agencia/gestion-logistica/exportar/',
            {'paquete_id': self.paquete.pk, 'fecha': str(self.f_futura), 'formato': 'CSV'},
            format='json',
        )
        self.assertEqual(resp_fut.status_code, 404)

        # Hoy tiene Pagado y Legacy(Pendiente) -> solo exporta el Pagado
        resp_hoy = self.client.post(
            '/api/agencia/gestion-logistica/exportar/',
            {'paquete_id': self.paquete.pk, 'fecha': str(self.hoy), 'formato': 'CSV'},
            format='json',
        )
        self.assertEqual(resp_hoy.status_code, 200)
        csv_ag = resp_hoy.content.decode('utf-8-sig')
        self.assertIn(f'TRX-{self.v_pagada.pk}', csv_ag)
        self.assertNotIn(f'TRX-{self.v_legacy.pk}', csv_ag)

        self.client.force_authenticate(self.proveedor)
        # Exportar detalles no pagados debe dar 404
        resp_unpaid = self.client.post(
            '/api/proveedor/gestion-logistica/exportar/',
            {'detalles_ids': [self.det_prod_pendiente.pk, self.det_prod_simulado.pk, self.det_prod_fallido.pk], 'formato': 'CSV'},
            format='json',
        )
        self.assertEqual(resp_unpaid.status_code, 404)

        mes = timezone.localtime(self.v_pagada.fecha).strftime('%Y-%m')
        resp_global = self.client.post(
            '/api/proveedor/gestion-logistica/exportar-global/',
            {'mes': mes, 'formato': 'CSV'},
            format='json',
        )
        self.assertEqual(resp_global.status_code, 200)
        csv_global = resp_global.content.decode('utf-8-sig')
        self.assertIn(f'TRX-{self.v_pagada.pk}', csv_global)
        self.assertNotIn(f'TRX-{self.v_pendiente.pk}', csv_global)
        self.assertNotIn(f'TRX-{self.v_simulada.pk}', csv_global)
        self.assertNotIn(f'TRX-{self.v_fallida.pk}', csv_global)

    def test_experiencias_and_recorridos_reject_legacy_unpaid_rows(self):
        self.client.force_authenticate(self.agencia)
        exp_dash = self.client.get('/api/experiencias/dashboard/')
        self.assertEqual(exp_dash.status_code, 200)
        self.assertEqual(len(exp_dash.data['registro']), 1)
        self.assertEqual(exp_dash.data['registro'][0]['personas'], 1)

        self.client.force_authenticate(self.turista)
        mis_exp = self.client.get('/api/turista/experiencias/')
        self.assertEqual(mis_exp.status_code, 200)
        self.assertEqual([e['id'] for e in mis_exp.data], [self.det_paq_pagado.pk])

        # Detalle no pagado no permite ver ni calificar feedback
        self.assertEqual(self.client.get(f'/api/experiencias/{self.det_paq_legacy.pk}/feedback/').status_code, 404)
        self.assertEqual(self.client.post(f'/api/experiencias/{self.det_paq_legacy.pk}/feedback/', {'puntuacion': 5}, format='json').status_code, 404)

        # Recorridos: si la venta pagada se cancela, el legacy con estado_pago='Pendiente' no habilita el recorrido
        self.det_paq_pagado.estado = 'Cancelado'
        self.det_paq_pagado.save(update_fields=['estado'])
        self.assertEqual(self.client.get('/api/turista/recorridos-habilitados/').data, [])
        self.assertEqual(self.client.get(f'/api/turista/paquetes/{self.paquete.pk}/recorrido/').status_code, 403)

    def test_catalog_counters_only_count_paid_while_cupos_keep_pending_holds(self):
        # Fijar fecha para probar cupos_disponibles
        self.paquete.tipo_paquete = 'fijo'
        self.paquete.fecha_realizacion = self.f_futura
        self.paquete.capacidad = 10
        self.paquete.save()
        # Quitar el hold de hoy para dejar solo los de self.f_futura (Pendiente=1, Simulado=2)
        ReservaFecha.objects.filter(venta=self.v_pagada).update(fecha=self.f_futura)

        self.client.force_authenticate(None)
        tours = self.client.get('/api/catalogo/tours/').data['results']
        tour = next(t for t in tours if t['id'] == self.paquete.pk)
        self.assertEqual(tour['reservas_totales'], 1)
        self.assertEqual(tour['num_calificaciones'], 1)
        # Pagado(1) + Pendiente(1) + Simulado(2) = 4 reservados -> 6 disponibles (Pendiente hold se mantiene)
        self.assertEqual(tour['cupos_disponibles'], 6)

        prods = self.client.get('/api/catalogo/productos/').data
        prod = next(p for p in prods if p['id'] == self.producto.pk)
        self.assertEqual(prod['ventas_totales'], 1)
        self.assertEqual(prod['num_calificaciones'], 0)

        det_tour = self.client.get(f'/api/catalogo/tours/{self.paquete.pk}/').data
        self.assertEqual(det_tour['reservas_totales'], 1)
        self.assertEqual(det_tour['cupos_disponibles'], 6)

        det_prod = self.client.get(f'/api/catalogo/productos/{self.producto.pk}/').data
        self.assertEqual(det_prod['ventas_totales'], 1)


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    CHECKOUT_MODE='pending',
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class TimezoneBogotaTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def test_settings_timezone_is_america_bogota(self):
        from django.conf import settings
        self.assertEqual(settings.TIME_ZONE, 'America/Bogota')
        self.assertTrue(settings.USE_TZ)

    def test_bogota_night_boundary_across_package_checkout_and_cancel(self):
        from .operaciones_pedidos import cancelar_tour

        # 2026-10-29 03:00 UTC == 2026-10-28 22:00 COT
        noche_bogota = timezone.datetime(2026, 10, 29, 3, 0, tzinfo=dt_timezone.utc)
        with patch('django.utils.timezone.now', return_value=noche_bogota):
            fijo = PaqueteTuristico.objects.create(
                nombre='Tour Noche Bogotá',
                descripcion='Salida hoy en COT',
                precio=Decimal('150.00'),
                duracion='1 día',
                capacidad=5,
                ubicacion='Leticia',
                agencia=self.agencia,
                tipo_paquete='fijo',
                fecha_realizacion=date(2026, 10, 28),
                activo=True,
            )
            self.assertTrue(fijo.activo)

            # GET /api/catalogo/tours/ no debe expirar el paquete del 2026-10-28
            self.assertEqual(self.client.get('/api/catalogo/tours/').status_code, 200)
            fijo.refresh_from_db()
            self.assertTrue(fijo.activo)

            # Checkout fijo para 2026-10-28 debe aceptarse
            venta_fija, _ = procesar_compra(self.turista, {
                'clave_operacion': str(uuid4()),
                'items': [{'tipo': 'tour', 'id': fijo.pk, 'cantidad': 1, 'fecha_reserva': '2026-10-28'}],
            })
            venta_fija.estado = 'Completado'
            venta_fija.estado_pago = 'Pagado'
            venta_fija.save(update_fields=['estado', 'estado_pago'])
            det_fijo = venta_fija.detalles_venta.get()
            det_fijo.estado = 'Confirmado'
            det_fijo.save(update_fields=['estado'])

            # Cancelación del tour de 2026-10-28 a las 22:00 COT debe permitirse
            cancelado = cancelar_tour(det_fijo.pk, self.turista)
            self.assertEqual(cancelado.estado, 'Cancelado')

            # Flexible: +7 días desde 2026-10-28 es 2026-11-04 (acepta 2026-11-04, rechaza 2026-11-03)
            with self.assertRaises(ValidationError):
                procesar_compra(self.turista, {
                    'clave_operacion': str(uuid4()),
                    'items': [{'tipo': 'tour', 'id': self.paquete.pk, 'cantidad': 1, 'fecha_reserva': '2026-11-03'}],
                })
            venta_flex, _ = procesar_compra(self.turista, {
                'clave_operacion': str(uuid4()),
                'items': [{'tipo': 'tour', 'id': self.paquete.pk, 'cantidad': 1, 'fecha_reserva': '2026-11-04'}],
            })
            self.assertEqual(venta_flex.reservas_fecha_venta.get().fecha, date(2026, 11, 4))

    def test_late_month_utc_sale_grouped_in_october_bogota(self):
        # 2026-11-01 02:00 UTC == 2026-10-31 21:00 COT
        cierre_oct = timezone.datetime(2026, 11, 1, 2, 0, tzinfo=dt_timezone.utc)
        venta = Venta.objects.create(
            usuario=self.turista, total=Decimal('300.75'), estado='Completado', estado_pago='Pagado',
        )
        Venta.objects.filter(pk=venta.pk).update(fecha=cierre_oct)
        Detalles_Venta.objects.create(
            venta=venta, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario=Decimal('100.25'), estado='Pendiente de Empaque',
        )
        Detalles_Venta.objects.create(
            venta=venta, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario=Decimal('200.50'), estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta, fecha=date(2026, 11, 15), cantidad=1)

        self.client.force_authenticate(self.turista)
        mis_res = self.client.get('/api/mis-reservas/')
        self.assertEqual(mis_res.status_code, 200)
        self.assertEqual(mis_res.data[0]['fecha_compra'], '2026-10-31')

        self.client.force_authenticate(self.proveedor)
        log_pr = self.client.get('/api/proveedor/gestion-logistica/')
        self.assertEqual(log_pr.status_code, 200)
        self.assertEqual(log_pr.data['reservasAgrupadas'][0]['reservasPorFecha'][0]['fecha'], '2026-10-31')

        kpis_oct = self.client.get('/api/dashboard/stats/?month=10&year=2026')
        self.assertEqual(kpis_oct.status_code, 200)
        kpis_map = {k['title']: k['value'] for k in kpis_oct.data['kpis']}
        self.assertEqual(kpis_map['Total Productos Vendidos'], '1')
        self.assertEqual(kpis_map['Ingresos Totales'], '$100')


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    ALLOW_WITHDRAWALS=True,
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class LiquidacionP006Tests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def _crear_venta_pagada(self, producto=None, paquete=None, cantidad=1, precio_unitario='100.25', estado='Entregado'):
        total = Decimal(str(precio_unitario)) * cantidad
        venta = Venta.objects.create(
            usuario=self.turista,
            total=total,
            estado='Completado',
            estado_pago='Pagado',
        )
        detalle = Detalles_Venta.objects.create(
            venta=venta,
            producto=producto,
            paquete=paquete,
            cantidad=cantidad,
            precio_unitario=Decimal(str(precio_unitario)),
            estado=estado,
        )
        return venta, detalle

    def test_saldos_excludes_llego_and_keeps_it_in_pendiente(self):
        _, detalle = self._crear_venta_pagada(producto=self.producto, precio_unitario='100.25', estado='Llegó')
        self.client.force_authenticate(self.proveedor)

        res = self.client.get('/api/liquidacion/saldos/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Decimal(str(res.data['saldo_disponible'])), Decimal('0'))
        self.assertEqual(Decimal(str(res.data['saldo_pendiente'])), Decimal('92.23'))
        self.assertEqual(Decimal(str(res.data['retiros_realizados'])), Decimal('0'))

        detalle.estado = 'Entregado'
        detalle.save(update_fields=['estado'])

        res_entregado = self.client.get('/api/liquidacion/saldos/')
        self.assertEqual(res_entregado.status_code, 200)
        self.assertEqual(Decimal(str(res_entregado.data['saldo_disponible'])), Decimal('92.23'))
        self.assertEqual(Decimal(str(res_entregado.data['saldo_pendiente'])), Decimal('0'))

    def test_reembolso_y_reembolsado_no_aportan_saldo_y_clasifican_como_reembolso(self):
        self._crear_venta_pagada(paquete=self.paquete, precio_unitario='200.50', estado='Reembolso')
        saldos_agencia = _calcular_saldos(self.agencia)
        self.assertEqual(saldos_agencia['saldo_disponible'], Decimal('0'))
        self.assertEqual(saldos_agencia['saldo_pendiente'], Decimal('0'))

        self.client.force_authenticate(self.agencia)
        movs_agencia = self.client.get('/api/liquidacion/movimientos/?tipo=reembolso')
        self.assertEqual(movs_agencia.status_code, 200)
        self.assertEqual(len(movs_agencia.data['movimientos']), 1)
        self.assertEqual(movs_agencia.data['movimientos'][0]['tipo'], 'reembolso')
        self.assertEqual(movs_agencia.data['movimientos'][0]['estado'], 'Reembolso')

        self._crear_venta_pagada(producto=self.producto, precio_unitario='100.25', estado='Reembolsado')
        self._crear_venta_pagada(producto=self.producto, precio_unitario='100.25', estado='Devuelto')
        saldos_prov = _calcular_saldos(self.proveedor)
        self.assertEqual(saldos_prov['saldo_disponible'], Decimal('0'))
        self.assertEqual(saldos_prov['saldo_pendiente'], Decimal('0'))

        self.client.force_authenticate(self.proveedor)
        movs_prov = self.client.get('/api/liquidacion/movimientos/?tipo=reembolso')
        self.assertEqual(movs_prov.status_code, 200)
        self.assertEqual(len(movs_prov.data['movimientos']), 2)
        self.assertTrue(all(m['tipo'] == 'reembolso' for m in movs_prov.data['movimientos']))

    def test_metodos_retiro_excludes_pse_and_rejects_pse_post(self):
        self.client.force_authenticate(self.proveedor)
        saldos = self.client.get('/api/liquidacion/saldos/')
        self.assertEqual(saldos.status_code, 200)
        metodos = [m['id'] for m in saldos.data['metodos_retiro']]
        self.assertEqual(metodos, ['transferencia_bancaria', 'nequi', 'daviplata'])
        self.assertNotIn('pse', metodos)

        resp = self.client.post(
            '/api/liquidacion/solicitar-retiro/',
            {
                'monto': '50.00',
                'metodo': 'pse',
                'datos_bancarios': {'cuenta': '3001234567', 'titular': 'Persona', 'numero': '123456'},
            },
            format='json',
        )
        self.assertEqual(resp.status_code, 400)

    def test_retiro_decimal_y_campos_transferencia_y_billetera(self):
        self._crear_venta_pagada(producto=self.producto, precio_unitario='20000.00', estado='Entregado')
        self.client.force_authenticate(self.proveedor)

        resp_nequi = self.client.post(
            '/api/liquidacion/solicitar-retiro/',
            {
                'monto': '10000.50',
                'metodo': 'nequi',
                'datos_bancarios': {
                    'cuenta': ' 3001234567 ',
                    'titular': ' Proveedor Demo ',
                    'numero': ' 900123456 ',
                    'banco': '',
                },
            },
            format='json',
        )
        self.assertEqual(resp_nequi.status_code, 201)
        self.assertIn('estimado', resp_nequi.data)
        solicitud = SolicitudRetiro.objects.get()
        self.assertEqual(solicitud.monto, Decimal('10000.50'))
        self.assertEqual(solicitud.cuenta, '3001234567')

        operator = Usuario.objects.create_user(username='staff-p006', email='staff-p006@example.test', is_staff=True)
        cambiar_estado(solicitud.pk, 'Procesando', operator)
        cambiar_estado(solicitud.pk, 'Pagado', operator)

        saldos = self.client.get('/api/liquidacion/saldos/')
        self.assertEqual(saldos.status_code, 200)
        self.assertEqual(Decimal(str(saldos.data['retiros_realizados'])), Decimal('10000.50'))

        bad_wallet = self.client.post(
            '/api/liquidacion/solicitar-retiro/',
            {
                'monto': '100.00',
                'metodo': 'daviplata',
                'datos_bancarios': {'cuenta': '300123', 'titular': 'Persona', 'numero': '123456'},
            },
            format='json',
        )
        self.assertEqual(bad_wallet.status_code, 400)

        missing_doc_bank = self.client.post(
            '/api/liquidacion/solicitar-retiro/',
            {
                'monto': '100.00',
                'metodo': 'transferencia_bancaria',
                'datos_bancarios': {'banco': 'Bancolombia', 'tipo_cuenta': 'ahorros', 'cuenta': '123456789', 'titular': 'Persona'},
            },
            format='json',
        )
        self.assertEqual(missing_doc_bank.status_code, 400)

        ok_bank = self.client.post(
            '/api/liquidacion/solicitar-retiro/',
            {
                'monto': '100.00',
                'metodo': 'transferencia_bancaria',
                'datos_bancarios': {
                    'banco': 'Bancolombia',
                    'tipo_cuenta': 'ahorros',
                    'cuenta': '123456789',
                    'titular': 'Persona',
                    'numero': '900123456',
                },
            },
            format='json',
        )
        self.assertEqual(ok_bank.status_code, 201)

    def test_movimientos_paginacion_bounds_y_fechas_invalidas(self):
        self.client.force_authenticate(self.proveedor)
        for qs in [
            'page=0',
            'page=-1',
            'page=abc',
            'page_size=0',
            'page_size=-5',
            'page_size=101',
            'fecha_desde=invalida',
            'fecha_desde=2026-11-10&fecha_hasta=2026-11-01',
        ]:
            with self.subTest(qs=qs):
                self.assertEqual(self.client.get(f'/api/liquidacion/movimientos/?{qs}').status_code, 400)

        self.assertEqual(self.client.get('/api/liquidacion/exportar/?fecha_desde=invalida').status_code, 400)

        high_page = self.client.get('/api/liquidacion/movimientos/?page=999')
        self.assertEqual(high_page.status_code, 200)
        self.assertEqual(high_page.data['movimientos'], [])
        self.assertEqual(high_page.data['pagination']['page'], 999)

    def test_exportar_pdf_xml_escape_nombre_empresa_y_bogota_tz(self):
        import io
        import openpyxl

        self.proveedor.nombre_empresa = 'Artesanías & Selva <Amazonas>'
        self.proveedor.save(update_fields=['nombre_empresa'])

        venta, _ = self._crear_venta_pagada(producto=self.producto, precio_unitario='100.25', estado='Entregado')
        cierre_oct = timezone.datetime(2026, 11, 1, 2, 0, tzinfo=dt_timezone.utc)  # 2026-10-31 21:00 COT
        Venta.objects.filter(pk=venta.pk).update(fecha=cierre_oct)

        self.client.force_authenticate(self.proveedor)
        movs = self.client.get('/api/liquidacion/movimientos/')
        self.assertEqual(movs.status_code, 200)
        self.assertTrue(movs.data['movimientos'][0]['fecha'].startswith('2026-10-31'))

        pdf_resp = self.client.get('/api/liquidacion/exportar/?formato=pdf')
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_resp.content.startswith(b'%PDF'))

        xls_resp = self.client.get('/api/liquidacion/exportar/?formato=xls')
        self.assertEqual(xls_resp.status_code, 200)
        wb = openpyxl.load_workbook(io.BytesIO(xls_resp.content))
        ws = wb.active
        self.assertIn('Artesanías & Selva <Amazonas>', ws['A1'].value)
        self.assertEqual(ws['B3'].value, '2026-10-31')

        csv_resp = self.client.get('/api/liquidacion/exportar/?formato=csv')
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn('2026-10-31', csv_resp.content.decode('utf-8-sig'))


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    CHECKOUT_MODE='pending',
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class CarritoPaquetesTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()
        self.client.force_authenticate(self.turista)
        self.hoy = timezone.localdate()

    def test_get_carrito_hydrates_stock_cupos_and_disponible(self):
        self.producto.stock = 4
        self.producto.disponible = True
        self.producto.save(update_fields=['stock', 'disponible'])

        fijo = PaqueteTuristico.objects.create(
            nombre='Tour Fijo',
            descripcion='Salida fija',
            precio='150.00',
            duracion='1 día',
            capacidad=5,
            ubicacion='Leticia',
            agencia=self.agencia,
            tipo_paquete='fijo',
            fecha_realizacion=self.hoy + timedelta(days=10),
        )
        self.paquete.capacidad = 6
        self.paquete.save(update_fields=['capacidad'])

        venta = Venta.objects.create(usuario=self.otro, total='300.00', estado='Completado', estado_pago='Pagado')
        Detalles_Venta.objects.create(venta=venta, paquete=fijo, cantidad=2, precio_unitario='150.00', estado='Confirmado')
        ReservaFecha.objects.create(paquete=fijo, venta=venta, fecha=fijo.fecha_realizacion, cantidad=2)

        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        Items.objects.create(carrito=carrito, producto=self.producto, precio=self.producto.precio, cantidad=1)
        Items.objects.create(carrito=carrito, paquetes=fijo, precio=fijo.precio, cantidad=1, fecha_reserva=fijo.fecha_realizacion)
        Items.objects.create(carrito=carrito, paquetes=self.paquete, precio=self.paquete.precio, cantidad=1, fecha_reserva=None)

        res = self.client.get('/api/carrito/')
        self.assertEqual(res.status_code, 200)
        por_tipo = {(i['tipo'], i['item_id']): i for i in res.data}

        self.assertEqual(por_tipo[('producto', self.producto.pk)]['stock'], 4)
        self.assertTrue(por_tipo[('producto', self.producto.pk)]['disponible'])
        self.assertEqual(por_tipo[('paquete', fijo.pk)]['stock'], 3)
        self.assertEqual(por_tipo[('paquete', fijo.pk)]['tipo_paquete'], 'fijo')
        self.assertTrue(por_tipo[('paquete', fijo.pk)]['disponible'])
        self.assertEqual(por_tipo[('paquete', self.paquete.pk)]['stock'], 6)
        self.assertEqual(por_tipo[('paquete', self.paquete.pk)]['tipo_paquete'], 'flexible')
        self.assertTrue(por_tipo[('paquete', self.paquete.pk)]['disponible'])

        self.producto.disponible = False
        self.producto.save(update_fields=['disponible'])
        res2 = self.client.get('/api/carrito/')
        prod_item = next(i for i in res2.data if i['tipo'] == 'producto')
        self.assertFalse(prod_item['disponible'])

    def test_carrito_post_flexible_allows_null_fecha_and_validates_7_days_when_provided(self):
        r_null = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 1, 'fecha_reserva': None},
            format='json',
        )
        self.assertEqual(r_null.status_code, 201)
        self.assertIsNone(Items.objects.get(pk=r_null.data['id']).fecha_reserva)

        r_short = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 1, 'fecha_reserva': str(self.hoy + timedelta(days=6))},
            format='json',
        )
        self.assertEqual(r_short.status_code, 400)

        fecha_ok = self.hoy + timedelta(days=7)
        r_ok = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 1, 'fecha_reserva': str(fecha_ok)},
            format='json',
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(Items.objects.get(pk=r_ok.data['id']).fecha_reserva, fecha_ok)

    def test_carrito_post_and_patch_enforce_package_capacity(self):
        self.paquete.capacidad = 2
        self.paquete.save(update_fields=['capacidad'])
        fecha_tour = self.hoy + timedelta(days=10)

        r_over_null = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 3, 'fecha_reserva': None},
            format='json',
        )
        self.assertEqual(r_over_null.status_code, 400)

        r_over = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 3, 'fecha_reserva': str(fecha_tour)},
            format='json',
        )
        self.assertEqual(r_over.status_code, 400)

        venta = Venta.objects.create(usuario=self.otro, total='200.50', estado='Completado', estado_pago='Pagado')
        Detalles_Venta.objects.create(venta=venta, paquete=self.paquete, cantidad=1, precio_unitario='200.50', estado='Confirmado')
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta, fecha=fecha_tour, cantidad=1)

        r_over_rem = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 2, 'fecha_reserva': str(fecha_tour)},
            format='json',
        )
        self.assertEqual(r_over_rem.status_code, 400)

        r_ok = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 1, 'fecha_reserva': str(fecha_tour)},
            format='json',
        )
        self.assertEqual(r_ok.status_code, 201)
        item_id = r_ok.data['id']

        r_patch_over = self.client.patch(f'/api/carrito/{item_id}/', {'cantidad': 2}, format='json')
        self.assertEqual(r_patch_over.status_code, 400)

        r_patch_clear = self.client.patch(f'/api/carrito/{item_id}/', {'fecha_reserva': ''}, format='json')
        self.assertEqual(r_patch_clear.status_code, 200)
        self.assertIsNone(Items.objects.get(pk=item_id).fecha_reserva)

    def test_carrito_post_fixed_package_requires_exact_valid_date_and_only_turista(self):
        fecha_fija = self.hoy + timedelta(days=10)
        fijo = PaqueteTuristico.objects.create(
            nombre='Fijo Selva',
            descripcion='Tour fijo',
            precio='150.00',
            duracion='1 día',
            capacidad=4,
            ubicacion='Leticia',
            agencia=self.agencia,
            tipo_paquete='fijo',
            fecha_realizacion=fecha_fija,
        )

        r_ok = self.client.post(
            '/api/carrito/',
            {'paquetes': fijo.pk, 'cantidad': 1, 'fecha_reserva': None},
            format='json',
        )
        self.assertEqual(r_ok.status_code, 201)
        self.assertEqual(Items.objects.get(pk=r_ok.data['id']).fecha_reserva, fecha_fija)

        r_wrong_date = self.client.post(
            '/api/carrito/',
            {'paquetes': fijo.pk, 'cantidad': 1, 'fecha_reserva': str(self.hoy + timedelta(days=12))},
            format='json',
        )
        self.assertEqual(r_wrong_date.status_code, 400)

        self.client.force_authenticate(self.agencia)
        r_agencia = self.client.post(
            '/api/carrito/',
            {'paquetes': fijo.pk, 'cantidad': 1},
            format='json',
        )
        self.assertEqual(r_agencia.status_code, 403)

        ayer = self.hoy - timedelta(days=1)
        PaqueteTuristico.objects.filter(pk=fijo.pk).update(fecha_realizacion=ayer, activo=True)

        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(f'/api/catalogo/tours/{fijo.pk}/').status_code, 404)
        fijo.refresh_from_db()
        self.assertFalse(fijo.activo)

        PaqueteTuristico.objects.filter(pk=fijo.pk).update(activo=True)
        self.client.force_authenticate(self.turista)
        self.assertEqual(self.client.post('/api/carrito/', {'paquetes': fijo.pk, 'cantidad': 1}, format='json').status_code, 404)

    def test_patch_carrito_validates_package_cupos_and_product_availability(self):
        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        item_prod = Items.objects.create(carrito=carrito, producto=self.producto, precio=self.producto.precio, cantidad=1)
        item_paq = Items.objects.create(carrito=carrito, paquetes=self.paquete, precio=self.paquete.precio, cantidad=1)

        self.assertEqual(self.client.patch(f'/api/carrito/{item_prod.pk}/', {'cantidad': 4}, format='json').status_code, 400)

        self.producto.disponible = False
        self.producto.save(update_fields=['disponible'])
        self.assertEqual(self.client.patch(f'/api/carrito/{item_prod.pk}/', {'cantidad': 1}, format='json').status_code, 400)

        self.assertEqual(
            self.client.patch(f'/api/carrito/{item_paq.pk}/', {'fecha_reserva': str(self.hoy + timedelta(days=3))}, format='json').status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(f'/api/carrito/{item_paq.pk}/', {'fecha_reserva': str(self.hoy + timedelta(days=8))}, format='json').status_code,
            200,
        )
        self.assertEqual(
            self.client.patch(f'/api/carrito/{item_paq.pk}/', {'cantidad': 4}, format='json').status_code,
            400,
        )

    def test_post_carrito_fijo_rejects_excess_cupos_and_updates_existing_item(self):
        fecha_fija = self.hoy + timedelta(days=10)
        fijo = PaqueteTuristico.objects.create(
            nombre='Fijo Cupos',
            descripcion='Tour fijo',
            precio='150.00',
            duracion='1 día',
            capacidad=3,
            ubicacion='Leticia',
            agencia=self.agencia,
            tipo_paquete='fijo',
            fecha_realizacion=fecha_fija,
        )
        venta = Venta.objects.create(usuario=self.otro, total='300.00', estado='Completado', estado_pago='Pagado')
        Detalles_Venta.objects.create(venta=venta, paquete=fijo, cantidad=2, precio_unitario='150.00', estado='Confirmado')
        ReservaFecha.objects.create(paquete=fijo, venta=venta, fecha=fecha_fija, cantidad=2)

        self.assertEqual(self.client.post('/api/carrito/', {'paquetes': fijo.pk, 'cantidad': 2}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/carrito/', {'paquetes': fijo.pk, 'cantidad': 1}, format='json').status_code, 201)
        self.assertEqual(self.client.post('/api/carrito/', {'paquetes': fijo.pk, 'cantidad': 1}, format='json').status_code, 200)
        self.assertEqual(Items.objects.filter(carrito__usuario=self.turista, paquetes=fijo).count(), 1)

        fecha_flex = self.hoy + timedelta(days=9)
        self.assertEqual(self.client.post('/api/carrito/', {'paquetes': self.paquete.pk, 'cantidad': 1}, format='json').status_code, 201)
        r_dup = self.client.post(
            '/api/carrito/',
            {'paquetes': self.paquete.pk, 'cantidad': 2, 'fecha_reserva': str(fecha_flex)},
            format='json',
        )
        self.assertEqual(r_dup.status_code, 200)
        item_flex = Items.objects.get(carrito__usuario=self.turista, paquetes=self.paquete)
        self.assertEqual(item_flex.cantidad, 2)
        self.assertEqual(item_flex.fecha_reserva, fecha_flex)


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    FRONTEND_URL='https://amazoniaviva.adsoproject.dev',
    EMAIL_VERIFICATION_REQUIRED=True,
    EMAIL_VERIFICATION_TIMEOUT=86400,
    PASSWORD_RESET_TIMEOUT=3600,
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class AuthVerificationAndRecoveryTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        mail.outbox.clear()

    def _extract_query_params(self, body):
        import re
        match = re.search(r'https://[^\s]+', body)
        self.assertIsNotNone(match, f'No URL found in email body: {body}')
        return parse_qs(urlparse(match.group(0)).query)

    def test_signup_creates_unverified_user_and_sends_verification_email(self):
        cases = [
            (
                '/api/signup/turista/',
                {
                    'first_name': 'Ana',
                    'last_name': 'Rios',
                    'username': 'anarios',
                    'email': '  AnaRios@Example.Test ',
                    'fecha_nacimiento': '1995-05-12',
                    'numero_identidad': '1098765432',
                    'numero_telefonico': '3001112233',
                    'password': 'A-strong-pass-123!',
                    'acepta_terminos': True,
                },
                'anarios@example.test',
            ),
            (
                '/api/signup/agencia/',
                {
                    'nombre_agencia': 'Selva Tours',
                    'username': 'selvatours',
                    'email': 'SelvaTours@Example.Test',
                    'numero_telefonico': '3002223344',
                    'password': 'A-strong-pass-456!',
                    'acepta_terminos': True,
                },
                'selvatours@example.test',
            ),
            (
                '/api/signup/proveedor/',
                {
                    'nombre_empresa': 'Artesanias Rio',
                    'username': 'artesaniasrio',
                    'email': 'Artesanias@Example.Test',
                    'numero_telefonico': '3003334455',
                    'password': 'A-strong-pass-789!',
                    'acepta_terminos': True,
                },
                'artesanias@example.test',
            ),
        ]

        for idx, (path, data, expected_email) in enumerate(cases, start=1):
            with self.subTest(path=path):
                res = self.client.post(path, data, format='json')
                self.assertEqual(res.status_code, 201)
                self.assertTrue(res.data['exito'])
                self.assertTrue(res.data['requiere_verificacion'])
                self.assertTrue(res.data['email_enviado'])

                user = Usuario.objects.get(email=expected_email)
                self.assertFalse(user.email_verificado)
                self.assertTrue(user.is_active)
                self.assertIsNotNone(user.verificacion_enviada_en)
                self.assertIsNotNone(user.terminos_aceptados_en)

                self.assertEqual(len(mail.outbox), idx)
                sent = mail.outbox[-1]
                self.assertEqual(sent.to, [expected_email])
                self.assertIn('https://amazoniaviva.adsoproject.dev/auth/verificar-email?token=', sent.body)

        dup = self.client.post(
            '/api/signup/turista/',
            {
                'username': 'anarios2',
                'email': 'ANARIOS@EXAMPLE.TEST',
                'fecha_nacimiento': '1995-05-12',
                'numero_identidad': '1098765499',
                'password': 'A-strong-pass-123!',
                'acepta_terminos': True,
            },
            format='json',
        )
        self.assertEqual(dup.status_code, 400)
        self.assertIn('email', dup.data)

        check_email = self.client.post('/api/verificaremail/', {'email': 'ANARIOS@EXAMPLE.TEST'}, format='json')
        self.assertEqual(check_email.status_code, 200)
        self.assertTrue(check_email.data['email'])

    def test_login_blocked_until_email_verified_and_allowed_after(self):
        signup_res = self.client.post(
            '/api/signup/turista/',
            {
                'username': 'viajeroverif',
                'email': 'ViajeroVerif@Example.Test',
                'fecha_nacimiento': '1994-03-10',
                'numero_identidad': '88990011',
                'password': 'A-strong-pass-123!',
                'acepta_terminos': True,
            },
            format='json',
        )
        self.assertEqual(signup_res.status_code, 201)
        token = self._extract_query_params(mail.outbox[0].body)['token'][0]

        wrong_pw = self.client.post(
            '/api/login/',
            {'email': 'viajeroverif@example.test', 'password': 'wrong-password'},
            format='json',
        )
        self.assertEqual(wrong_pw.status_code, 401)

        blocked = self.client.post(
            '/api/login/',
            {'email': '  VIAJEROVERIF@Example.Test ', 'password': 'A-strong-pass-123!'},
            format='json',
        )
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.data['code'], 'email_not_verified')
        self.assertIs(blocked.data['email_verificado'], False)
        self.assertIs(blocked.json()['email_verificado'], False)

        verify_res = self.client.post('/api/auth/verificar-email/', {'token': token}, format='json')
        self.assertEqual(verify_res.status_code, 200)
        self.assertTrue(verify_res.data['exito'])

        user = Usuario.objects.get(email='viajeroverif@example.test')
        self.assertTrue(user.email_verificado)
        self.assertIsNotNone(user.email_verificado_en)

        login_res = self.client.post(
            '/api/login/',
            {'email': 'VIAJEROVERIF@example.test', 'password': 'A-strong-pass-123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertIn('access', login_res.data)
        self.assertIn('refresh', login_res.data)
        self.assertTrue(login_res.data['usuario']['email_verificado'])

    def test_verification_token_single_use_invalid_and_expired(self):
        from .auth_emails import generar_token_verificacion

        self.client.post(
            '/api/signup/turista/',
            {
                'username': 'singleuse',
                'email': 'singleuse@example.test',
                'fecha_nacimiento': '1994-03-10',
                'numero_identidad': '77889900',
                'password': 'A-strong-pass-123!',
                'acepta_terminos': True,
            },
            format='json',
        )
        token = self._extract_query_params(mail.outbox[0].body)['token'][0]

        first = self.client.post('/api/auth/verificar-email/', {'token': token}, format='json')
        self.assertEqual(first.status_code, 200)

        reuse = self.client.post('/api/auth/verificar-email/', {'token': token}, format='json')
        self.assertEqual(reuse.status_code, 400)
        self.assertEqual(reuse.data['code'], 'already_verified')

        invalid = self.client.post('/api/auth/verificar-email/', {'token': 'invalid.tampered.token'}, format='json')
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.data['code'], 'token_invalid')

        unverified = Turista.objects.create_user(
            username='expirado',
            email='expirado@example.test',
            password='A-strong-pass-123!',
            fecha_nacimiento='1990-01-01',
            numero_identidad='11223344',
        )
        exp_token = generar_token_verificacion(unverified)
        with override_settings(EMAIL_VERIFICATION_TIMEOUT=-1):
            expired = self.client.post('/api/auth/verificar-email/', {'token': exp_token}, format='json')
        self.assertEqual(expired.status_code, 400)
        self.assertEqual(expired.data['code'], 'token_expired')

    def test_resend_verification_non_enumeration_cooldown_and_throttle(self):
        unknown = self.client.post('/api/auth/reenviar-verificacion/', {'email': 'nonexistent@example.test'}, format='json')
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

        verified = Turista.objects.create_user(
            username='alreadyverif',
            email='alreadyverif@example.test',
            password='A-strong-pass-123!',
            fecha_nacimiento='1992-02-02',
            numero_identidad='44556677',
            email_verificado=True,
        )
        res_verified = self.client.post('/api/auth/reenviar-verificacion/', {'email': verified.email}, format='json')
        self.assertEqual(res_verified.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

        self.client.post(
            '/api/signup/turista/',
            {
                'username': 'cooldownuser',
                'email': 'cooldown@example.test',
                'fecha_nacimiento': '1993-03-03',
                'numero_identidad': '55667788',
                'password': 'A-strong-pass-123!',
                'acepta_terminos': True,
            },
            format='json',
        )
        self.assertEqual(len(mail.outbox), 1)
        mail.outbox.clear()

        within_cooldown = self.client.post('/api/auth/reenviar-verificacion/', {'email': 'cooldown@example.test'}, format='json')
        self.assertEqual(within_cooldown.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

        Usuario.objects.filter(email='cooldown@example.test').update(
            verificacion_enviada_en=timezone.now() - timedelta(seconds=61)
        )
        after_cooldown = self.client.post('/api/auth/reenviar-verificacion/', {'email': 'COOLDOWN@EXAMPLE.TEST'}, format='json')
        self.assertEqual(after_cooldown.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

        IntentosCredenciales.objects.all().delete()
        for _ in range(5):
            r = self.client.post('/api/auth/reenviar-verificacion/', {'email': 'nonexistent@example.test'}, format='json')
            self.assertEqual(r.status_code, 200)
        throttled = self.client.post('/api/auth/reenviar-verificacion/', {'email': 'nonexistent@example.test'}, format='json')
        self.assertEqual(throttled.status_code, 429)

    @override_settings(EMAIL_VERIFICATION_REQUIRED=False)
    def test_email_verification_flag_disabled_allows_immediate_login(self):
        Turista.objects.create_user(
            username='unverif_allowed',
            email='unverif_allowed@example.test',
            password='A-strong-pass-123!',
            fecha_nacimiento='1990-01-01',
            numero_identidad='33445566',
            email_verificado=False,
        )
        login_res = self.client.post(
            '/api/login/',
            {'email': 'unverif_allowed@example.test', 'password': 'A-strong-pass-123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertIn('access', login_res.data)

        signup_res = self.client.post(
            '/api/signup/turista/',
            {
                'username': 'flagoffsignup',
                'email': 'flagoffsignup@example.test',
                'fecha_nacimiento': '1991-01-01',
                'numero_identidad': '99881122',
                'password': 'A-strong-pass-123!',
                'acepta_terminos': True,
            },
            format='json',
        )
        self.assertEqual(signup_res.status_code, 201)
        self.assertFalse(signup_res.data['requiere_verificacion'])
        self.assertTrue(Usuario.objects.get(email='flagoffsignup@example.test').email_verificado)

    def test_password_reset_request_non_enumeration_and_sends_email(self):
        unknown = self.client.post('/api/auth/password-reset/', {'email': 'nobody@example.test'}, format='json')
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

        Turista.objects.create_user(
            username='inactivo_reset',
            email='inactivo@example.test',
            password='A-strong-pass-123!',
            fecha_nacimiento='1990-01-01',
            numero_identidad='12312312',
            is_active=False,
        )
        res_inactive = self.client.post('/api/auth/password-reset/', {'email': 'inactivo@example.test'}, format='json')
        self.assertEqual(res_inactive.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

        Turista.objects.create_user(
            username='turista_reset',
            email='turistareset@example.test',
            password='A-strong-pass-123!',
            fecha_nacimiento='1990-01-01',
            numero_identidad='98798798',
        )
        res_active = self.client.post('/api/auth/password-reset/', {'email': '  TuristaReset@Example.Test  '}, format='json')
        self.assertEqual(res_active.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('https://amazoniaviva.adsoproject.dev/auth/restablecer-password?uid=', mail.outbox[0].body)
        self.assertIn('&token=', mail.outbox[0].body)

        IntentosCredenciales.objects.all().delete()
        for _ in range(5):
            self.assertEqual(self.client.post('/api/auth/password-reset/', {'email': 'nobody@example.test'}, format='json').status_code, 200)
        self.assertEqual(self.client.post('/api/auth/password-reset/', {'email': 'nobody@example.test'}, format='json').status_code, 429)

    def test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token(self):
        user = Turista.objects.create_user(
            username='resetconfirm',
            email='resetconfirm@example.test',
            password='Old-Strong-Pass-111!',
            fecha_nacimiento='1990-01-01',
            numero_identidad='65465465',
            email_verificado=False,
        )
        old_refresh = RefreshToken.for_user(user)

        self.client.post('/api/auth/password-reset/', {'email': user.email}, format='json')
        self.assertEqual(len(mail.outbox), 1)
        qs = self._extract_query_params(mail.outbox[0].body)
        uid, token = qs['uid'][0], qs['token'][0]

        weak = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'uid': uid, 'token': token, 'new_password': '123', 'confirm_password': '123'},
            format='json',
        )
        self.assertEqual(weak.status_code, 400)
        self.assertIn('new_password', weak.data)

        mismatch = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'uid': uid, 'token': token, 'new_password': 'New-Strong-Pass-222!', 'confirm_password': 'Different-Pass-333!'},
            format='json',
        )
        self.assertEqual(mismatch.status_code, 400)
        self.assertIn('confirm_password', mismatch.data)

        confirm = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'uid': uid, 'token': token, 'new_password': 'New-Strong-Pass-222!', 'confirm_password': 'New-Strong-Pass-222!'},
            format='json',
        )
        self.assertEqual(confirm.status_code, 200)
        self.assertTrue(confirm.data['exito'])

        user.refresh_from_db()
        self.assertTrue(user.email_verificado)
        self.assertTrue(BlacklistedToken.objects.filter(token__user=user).exists())

        old_login = self.client.post('/api/login/', {'email': user.email, 'password': 'Old-Strong-Pass-111!'}, format='json')
        self.assertEqual(old_login.status_code, 401)

        new_login = self.client.post('/api/login/', {'email': user.email, 'password': 'New-Strong-Pass-222!'}, format='json')
        self.assertEqual(new_login.status_code, 200)

        refresh_attempt = self.client.post('/api/token/refresh/', {'refresh': str(old_refresh)}, format='json')
        self.assertEqual(refresh_attempt.status_code, 401)

        IntentosCredenciales.objects.all().delete()
        replay = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'uid': uid, 'token': token, 'new_password': 'Another-Strong-Pass-444!'},
            format='json',
        )
        self.assertEqual(replay.status_code, 400)
        self.assertEqual(replay.data['code'], 'token_invalid')

    def test_password_reset_confirm_rejects_invalid_or_expired_token(self):
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        user = Turista.objects.create_user(
            username='resetbad',
            email='resetbad@example.test',
            password='Old-Strong-Pass-111!',
            fecha_nacimiento='1990-01-01',
            numero_identidad='11122233',
        )
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        bad_uid = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'uid': 'YWJj', 'token': token, 'new_password': 'New-Strong-Pass-222!'},
            format='json',
        )
        self.assertEqual(bad_uid.status_code, 400)
        self.assertEqual(bad_uid.data['code'], 'token_invalid')

        bad_token = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'uid': uid, 'token': 'invalid-token', 'new_password': 'New-Strong-Pass-222!'},
            format='json',
        )
        self.assertEqual(bad_token.status_code, 400)
        self.assertEqual(bad_token.data['code'], 'token_invalid')

        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            expired = self.client.post(
                '/api/auth/password-reset/confirm/',
                {'uid': uid, 'token': token, 'new_password': 'New-Strong-Pass-222!'},
                format='json',
            )
        self.assertEqual(expired.status_code, 400)
        self.assertEqual(expired.data['code'], 'token_invalid')

    def test_create_superuser_sets_email_verificado_true(self):
        admin_user = Usuario.objects.create_superuser(
            username='admin_m5',
            email='admin_m5@example.test',
            password='Admin-Strong-Pass-999!',
        )
        self.assertTrue(admin_user.email_verificado)
        self.assertIsNotNone(admin_user.email_verificado_en)

    def test_auth_throttles_handle_non_dict_json_body_without_500(self):
        for path in ('/api/login/', '/api/auth/password-reset/'):
            res = self.client.post(path, [], format='json')
            self.assertEqual(res.status_code, 400)


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class LegalVerificationRemovalTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def test_verificar_credenciales_and_mock_fixture_removed(self):
        from . import views

        fixture_path = os.path.join(settings.BASE_DIR, 'autenticacion', 'fixtures', 'datos_gobierno.json')
        self.assertFalse(os.path.exists(fixture_path))
        self.assertFalse(hasattr(views, 'VerificarCredenciales'))

        for actor in (None, self.agencia, self.proveedor, self.turista):
            self.client.force_authenticate(actor)
            res = self.client.post('/api/verificar-credenciales/', {'tipo': 'NIT', 'numero': '900123456'}, format='json')
            self.assertEqual(res.status_code, 404)

    def test_perfil_legal_fields_direct_save_format_validation_and_immutability(self):
        self.client.force_authenticate(self.agencia)

        for bad_payload in (
            {'nit': 'ABC-1'},
            {'nit': '123'},
            {'rut': 'XYZ'},
            {'rnt': '12'},
            {'rnt': 'RNT-123'},
        ):
            res_bad = self.client.patch('/api/perfil/', bad_payload, format='json')
            self.assertEqual(res_bad.status_code, 400)

        res_ok = self.client.patch(
            '/api/perfil/',
            {
                'nit': '901888777-2',
                'rut': '901888777-2',
                'rnt': '78452',
                'documentos_verificados_admin': True,
            },
            format='json',
        )
        self.assertEqual(res_ok.status_code, 200)
        self.assertEqual(res_ok.data['nit'], '901888777-2')
        self.assertEqual(res_ok.data['rut'], '901888777-2')
        self.assertEqual(res_ok.data['rnt'], '78452')
        self.assertTrue(res_ok.data['documentacion_registrada'])
        self.assertFalse(res_ok.data['documentos_verificados_admin'])

        self.agencia.refresh_from_db()
        self.assertFalse(self.agencia.documentos_verificados_admin)

        self.assertEqual(self.client.patch('/api/perfil/', {'nit': '900111222'}, format='json').status_code, 400)
        self.assertEqual(self.client.patch('/api/perfil/', {'nit': ''}, format='json').status_code, 400)
        self.assertEqual(self.client.patch('/api/perfil/', {'rut': ''}, format='json').status_code, 400)
        self.assertEqual(self.client.patch('/api/perfil/', {'rnt': '98765'}, format='json').status_code, 400)

        Agencia.objects.filter(pk=self.agencia.pk).update(rnt_registrado_at=timezone.now() - timedelta(days=31))
        res_renew = self.client.patch('/api/perfil/', {'rnt': '98765'}, format='json')
        self.assertEqual(res_renew.status_code, 200)
        self.assertEqual(res_renew.data['rnt'], '98765')

        self.client.force_authenticate(self.proveedor)
        res_blank = self.client.patch('/api/perfil/', {'nit': '   ', 'rut': ''}, format='json')
        self.assertEqual(res_blank.status_code, 200)
        self.proveedor.refresh_from_db()
        self.assertIsNone(self.proveedor.nit)
        self.assertIsNone(self.proveedor.rut)
        self.assertFalse(res_blank.data['documentacion_registrada'])

    def test_catalogo_proveedor_validado_requires_admin_verification_and_blank_strings_ignored(self):
        Agencia.objects.filter(pk=self.agencia.pk).update(nit='', rut='', rnt='', documentos_verificados_admin=False)
        Proveedor.objects.filter(pk=self.proveedor.pk).update(nit='', rut='', documentos_verificados_admin=False)

        tours_blank = self.client.get('/api/catalogo/tours/')
        self.assertEqual(tours_blank.status_code, 200)
        tour_item = next(x for x in tours_blank.data['results'] if x['id'] == self.paquete.pk)
        self.assertFalse(tour_item['proveedor_validado'])
        self.assertFalse(tour_item['documentacion_registrada'])

        prods_blank = self.client.get('/api/catalogo/productos/')
        self.assertEqual(prods_blank.status_code, 200)
        prod_item = next(x for x in prods_blank.data if x['id'] == self.producto.pk)
        self.assertFalse(prod_item['proveedor_validado'])
        self.assertFalse(prod_item['documentacion_registrada'])

        Agencia.objects.filter(pk=self.agencia.pk).update(nit='901888777-2')
        Proveedor.objects.filter(pk=self.proveedor.pk).update(nit='901888777-2')

        tours_reg = self.client.get('/api/catalogo/tours/')
        tour_item = next(x for x in tours_reg.data['results'] if x['id'] == self.paquete.pk)
        self.assertFalse(tour_item['proveedor_validado'])
        self.assertTrue(tour_item['documentacion_registrada'])

        prods_reg = self.client.get('/api/catalogo/productos/')
        prod_item = next(x for x in prods_reg.data if x['id'] == self.producto.pk)
        self.assertFalse(prod_item['proveedor_validado'])
        self.assertTrue(prod_item['documentacion_registrada'])

        Agencia.objects.filter(pk=self.agencia.pk).update(documentos_verificados_admin=True)
        Proveedor.objects.filter(pk=self.proveedor.pk).update(documentos_verificados_admin=True)

        tours_verif = self.client.get('/api/catalogo/tours/')
        tour_item = next(x for x in tours_verif.data['results'] if x['id'] == self.paquete.pk)
        self.assertTrue(tour_item['proveedor_validado'])

        prods_verif = self.client.get('/api/catalogo/productos/')
        prod_item = next(x for x in prods_verif.data if x['id'] == self.producto.pk)
        self.assertTrue(prod_item['proveedor_validado'])

    def test_dashboard_kpis_zero_state_and_role_restriction(self):
        self.client.force_authenticate(self.agencia)
        ag_res = self.client.get('/api/dashboard/stats/')
        self.assertEqual(ag_res.status_code, 200)
        kpis_ag = {k['title']: k for k in ag_res.data['kpis']}
        self.assertEqual(kpis_ag['Ingresos Totales']['value'], '$0')
        self.assertEqual(kpis_ag['Tours Vendidos']['value'], '0')
        self.assertTrue(all(v == 0 for v in ag_res.data['chart_data']['series'][0]['data']))

        self.client.force_authenticate(self.proveedor)
        pr_res = self.client.get('/api/dashboard/stats/')
        self.assertEqual(pr_res.status_code, 200)
        kpis_pr = {k['title']: k for k in pr_res.data['kpis']}
        self.assertEqual(kpis_pr['Ingresos Totales']['value'], '$0')
        self.assertEqual(kpis_pr['Total Productos Vendidos']['value'], '0')
        self.assertTrue(all(v == 0 for v in pr_res.data['chart_data']['series'][0]['data']))

        self.client.force_authenticate(self.turista)
        self.assertEqual(self.client.get('/api/dashboard/stats/').status_code, 403)


@override_settings(
    DEBUG=True,
    SECURE_SSL_REDIRECT=False,
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class ConfigLegalAndCancellationTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def test_config_legal_public_defaults_and_settings_override(self):
        res_default = self.client.get('/api/config/legal/')
        self.assertEqual(res_default.status_code, 200)
        self.assertEqual(res_default.data['razon_social'], 'Amazonia Viva')
        self.assertEqual(res_default.data['nit'], '')
        self.assertEqual(res_default.data['rnt'], '')
        self.assertNotIn('12345', str(res_default.data))
        tours_tiers = res_default.data['politica_cancelacion']['tours']
        self.assertEqual([(t['min_dias'], t['porcentaje']) for t in tours_tiers], [(30, 100), (15, 80), (7, 40), (0, 0)])
        self.assertEqual(res_default.data['politica_cancelacion']['pedidos_pendientes_minutos'], 30)
        self.assertTrue(res_default.data['politica_cancelacion']['requiere_conciliacion'])

        with override_settings(
            CORPORATE_LEGAL_NAME='Amazonia Viva SAS',
            CORPORATE_NIT='900111222-3',
            CORPORATE_RNT='54321',
            CORPORATE_SUPPORT_EMAIL='soporte@amazoniaviva.test',
            CORPORATE_PRIVACY_EMAIL='privacidad@amazoniaviva.test',
            CORPORATE_SUPPORT_PHONE='+57 3100000000',
            CORPORATE_CITY='Leticia, Amazonas',
        ):
            res_custom = self.client.get('/api/config/legal/')
        self.assertEqual(res_custom.status_code, 200)
        self.assertEqual(res_custom.data['razon_social'], 'Amazonia Viva SAS')
        self.assertEqual(res_custom.data['nit'], '900111222-3')
        self.assertEqual(res_custom.data['rnt'], '54321')
        self.assertEqual(res_custom.data['correo_soporte'], 'soporte@amazoniaviva.test')
        self.assertEqual(res_custom.data['correo_privacidad'], 'privacidad@amazoniaviva.test')
        self.assertEqual(res_custom.data['telefono_soporte'], '+57 3100000000')
        self.assertEqual(res_custom.data['ciudad'], 'Leticia, Amazonas')

    def test_signup_requires_acepta_terminos_and_persists_timestamp(self):
        endpoints = [
            (
                '/api/signup/turista/',
                {
                    'username': 'termsturista',
                    'email': 'termsturista@example.test',
                    'fecha_nacimiento': '1994-01-01',
                    'numero_identidad': '55112233',
                    'password': 'A-strong-pass-123!',
                },
            ),
            (
                '/api/signup/agencia/',
                {
                    'nombre_agencia': 'Terms Agencia',
                    'username': 'termsagencia',
                    'email': 'termsagencia@example.test',
                    'numero_telefonico': '3001110000',
                    'password': 'A-strong-pass-123!',
                },
            ),
            (
                '/api/signup/proveedor/',
                {
                    'nombre_empresa': 'Terms Proveedor',
                    'username': 'termsproveedor',
                    'email': 'termsproveedor@example.test',
                    'numero_telefonico': '3002220000',
                    'password': 'A-strong-pass-123!',
                },
            ),
        ]

        for path, base_payload in endpoints:
            with self.subTest(path=path):
                IntentosCredenciales.objects.all().delete()
                res_missing = self.client.post(path, base_payload, format='json')
                self.assertEqual(res_missing.status_code, 400)
                self.assertIn('acepta_terminos', res_missing.data)

                res_false = self.client.post(path, {**base_payload, 'acepta_terminos': False}, format='json')
                self.assertEqual(res_false.status_code, 400)
                self.assertIn('acepta_terminos', res_false.data)

                res_true = self.client.post(path, {**base_payload, 'acepta_terminos': True}, format='json')
                self.assertEqual(res_true.status_code, 201)
                user = Usuario.objects.get(email=base_payload['email'])
                self.assertIsNotNone(user.terminos_aceptados_en)

    def test_calcular_politica_cancelacion_tour_boundaries(self):
        from .operaciones_pedidos import calcular_politica_cancelacion_tour

        ref = date(2026, 10, 1)
        expected_tiers = [
            (30, 100),
            (29, 80),
            (15, 80),
            (14, 40),
            (7, 40),
            (6, 0),
            (0, 0),
        ]
        for dias, expected_pct in expected_tiers:
            with self.subTest(dias=dias):
                res = calcular_politica_cancelacion_tour(
                    ref + timedelta(days=dias),
                    precio_total=Decimal('200.00'),
                    fecha_referencia=ref,
                )
                self.assertEqual(res['dias_anticipacion'], dias)
                self.assertEqual(res['porcentaje_reembolso'], expected_pct)
                self.assertTrue(res['cupos_restaurados'])

        res_15 = calcular_politica_cancelacion_tour(
            ref + timedelta(days=15),
            precio_total=Decimal('200.00'),
            fecha_referencia=ref,
        )
        self.assertEqual(res_15['monto_reembolso_estimado'], Decimal('160.00'))

        res_agencia = calcular_politica_cancelacion_tour(
            ref + timedelta(days=2),
            precio_total=Decimal('200.00'),
            fecha_referencia=ref,
            agencia=True,
        )
        self.assertEqual(res_agencia['porcentaje_reembolso'], 100)
        self.assertEqual(res_agencia['monto_reembolso_estimado'], Decimal('200.00'))

        with self.assertRaises(ValidationError):
            calcular_politica_cancelacion_tour(ref - timedelta(days=1), fecha_referencia=ref)

    def test_cancelar_reserva_mis_reservas_and_logistica_agencia_politica(self):
        hoy = timezone.localdate()

        def crear_reserva(dias):
            venta = Venta.objects.create(
                usuario=self.turista, total=Decimal('200.50'), estado='Completado', estado_pago='Pagado',
            )
            det = Detalles_Venta.objects.create(
                venta=venta, producto=None, paquete=self.paquete,
                cantidad=1, precio_unitario=Decimal('200.50'), estado='Confirmado',
            )
            ReservaFecha.objects.create(paquete=self.paquete, venta=venta, fecha=hoy + timedelta(days=dias), cantidad=1)
            return det

        det_30 = crear_reserva(30)
        det_10 = crear_reserva(10)
        det_2 = crear_reserva(2)

        self.client.force_authenticate(self.turista)
        mis_res = self.client.get('/api/mis-reservas/')
        self.assertEqual(mis_res.status_code, 200)
        by_id = {r['id']: r for r in mis_res.data}
        self.assertEqual(by_id[det_30.pk]['politica_cancelacion']['porcentaje_reembolso'], 100)
        self.assertEqual(by_id[det_10.pk]['politica_cancelacion']['porcentaje_reembolso'], 40)
        self.assertEqual(by_id[det_2.pk]['politica_cancelacion']['porcentaje_reembolso'], 0)

        cancel_10 = self.client.patch(f'/api/mis-reservas/{det_10.pk}/cancelar/')
        self.assertEqual(cancel_10.status_code, 200)
        self.assertTrue(cancel_10.data['cupos_restaurados'])
        self.assertEqual(cancel_10.data['porcentaje_reembolso'], 40)
        self.assertTrue(cancel_10.data['requiere_conciliacion'])
        self.assertEqual(Decimal(str(cancel_10.data['monto_reembolso_estimado'])), Decimal('80.20'))

        cancel_2 = self.client.patch(f'/api/mis-reservas/{det_2.pk}/cancelar/')
        self.assertEqual(cancel_2.status_code, 200)
        self.assertTrue(cancel_2.data['cupos_restaurados'])
        self.assertEqual(cancel_2.data['porcentaje_reembolso'], 0)
        self.assertFalse(cancel_2.data['requiere_conciliacion'])
        self.assertIn('Sin reembolso', cancel_2.data['mensaje'])

        self.client.force_authenticate(self.agencia)
        anular_ag = self.client.post('/api/agencia/gestion-logistica/anular/', {'id_detalle': det_30.pk}, format='json')
        self.assertEqual(anular_ag.status_code, 200)
        self.assertEqual(anular_ag.data['estado'], 'Rechazado')

        log_ag = self.client.get('/api/agencia/gestion-logistica/')
        self.assertEqual(log_ag.status_code, 200)
        cancelaciones = {c['id_reserva']: c for c in log_ag.data['cancelaciones']}
        self.assertEqual(cancelaciones[str(det_30.venta_id)]['estado'], 'Rechazado')
        self.assertEqual(cancelaciones[str(det_30.venta_id)]['cancelado_por'], 'Agencia')
        self.assertEqual(cancelaciones[str(det_30.venta_id)]['porcentaje_reembolso'], 100)

        self.assertEqual(cancelaciones[str(det_10.venta_id)]['estado'], 'Cancelado')
        self.assertEqual(cancelaciones[str(det_10.venta_id)]['cancelado_por'], 'Turista')
        self.assertIsNone(cancelaciones[str(det_10.venta_id)]['porcentaje_reembolso'])


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class ExpirarPedidosCommandTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()

    def test_expirar_pedidos_releases_expired_pending_and_preserves_active_and_paid(self):
        self.producto.stock = 1
        self.producto.save(update_fields=['stock'])

        venta_expirada = Venta.objects.create(
            usuario=self.turista,
            total='300.75',
            estado='Pendiente',
            estado_pago='Pendiente',
            vence_en=timezone.now() - timedelta(minutes=5),
        )
        Detalles_Venta.objects.create(
            venta=venta_expirada,
            producto=self.producto,
            paquete=None,
            cantidad=2,
            precio_unitario='100.25',
            estado='Pendiente de Empaque',
        )
        Detalles_Venta.objects.create(
            venta=venta_expirada,
            producto=None,
            paquete=self.paquete,
            cantidad=1,
            precio_unitario='200.50',
            estado='Confirmado',
        )
        fecha_tour = timezone.localdate() + timedelta(days=10)
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta_expirada, fecha=fecha_tour, cantidad=1)

        venta_activa = Venta.objects.create(
            usuario=self.otro,
            total='200.50',
            estado='Pendiente',
            estado_pago='Pendiente',
            vence_en=timezone.now() + timedelta(minutes=20),
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta_activa, fecha=fecha_tour, cantidad=1)

        venta_pagada = Venta.objects.create(
            usuario=self.turista,
            total='200.50',
            estado='Completado',
            estado_pago='Pagado',
            vence_en=timezone.now() - timedelta(minutes=15),
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta_pagada, fecha=fecha_tour, cantidad=1)

        out = io.StringIO()
        call_command('expirar_pedidos', stdout=out)

        self.assertIn('Pedidos liberados: 1', out.getvalue())
        venta_expirada.refresh_from_db()
        venta_activa.refresh_from_db()
        venta_pagada.refresh_from_db()
        self.producto.refresh_from_db()

        self.assertEqual(venta_expirada.estado_pago, 'Fallido')
        self.assertEqual(venta_expirada.estado, 'Cancelado')
        self.assertEqual(self.producto.stock, 3)
        self.assertFalse(ReservaFecha.objects.filter(venta=venta_expirada).exists())
        self.assertEqual(venta_activa.estado_pago, 'Pendiente')
        self.assertTrue(ReservaFecha.objects.filter(venta=venta_activa).exists())
        self.assertEqual(venta_pagada.estado_pago, 'Pagado')
        self.assertTrue(ReservaFecha.objects.filter(venta=venta_pagada).exists())

    def test_expirar_pedidos_is_idempotent(self):
        venta_expirada = Venta.objects.create(
            usuario=self.turista,
            total='100.25',
            estado='Pendiente',
            estado_pago='Pendiente',
            vence_en=timezone.now() - timedelta(minutes=1),
        )
        Detalles_Venta.objects.create(
            venta=venta_expirada,
            producto=self.producto,
            paquete=None,
            cantidad=1,
            precio_unitario='100.25',
            estado='Pendiente de Empaque',
        )
        self.producto.stock = 2
        self.producto.save(update_fields=['stock'])

        out1 = io.StringIO()
        out2 = io.StringIO()
        call_command('expirar_pedidos', stdout=out1)
        call_command('expirar_pedidos', stdout=out2)

        self.producto.refresh_from_db()
        self.assertIn('Pedidos liberados: 1', out1.getvalue())
        self.assertIn('Pedidos liberados: 0', out2.getvalue())
        self.assertEqual(self.producto.stock, 3)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SeedCategoriasProductosTests(TransactionTestCase):
    reset_sequences = True

    def test_seed_idempotent_preserves_custom_categories_and_resets_sequence(self):
        call_command('seed_categorias_productos', verbosity=0)
        call_command('seed_categorias_productos', verbosity=0)
        self.assertEqual(Categorias.objects.count(), 16)

        proveedor = Proveedor.objects.create_user(
            username='prov-seed-cat',
            email='prov-seed-cat@example.test',
            password='A-safe-pass-938!',
            nombre_empresa='Prov Seed',
        )
        custom_cat = Categorias.objects.create(id=25, nombre='Artesanías Locales')
        prod = Productos.objects.create(
            nombre='Collar',
            sku='COL-25',
            precio='15000.00',
            stock=2,
            disponible=True,
            categorias=custom_cat,
            proveedor=proveedor,
        )

        call_command('seed_categorias_productos', verbosity=0)
        self.assertTrue(Categorias.objects.filter(pk=custom_cat.pk).exists())
        self.assertTrue(Productos.objects.filter(pk=prod.pk, categorias=custom_cat).exists())

        nueva_cat = Categorias.objects.create(nombre='Categoria Extra')
        self.assertGreater(nueva_cat.pk, 16)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DetalleFeedbackHardeningTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def test_agencia_buyer_can_rate_delivered_product_and_non_delivered_is_rejected(self):
        venta = Venta.objects.create(usuario=self.agencia, total='100.25', estado='Completado', estado_pago='Pagado')
        det_entregado = Detalles_Venta.objects.create(
            venta=venta, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario='100.25', estado='Entregado',
        )
        det_en_ruta = Detalles_Venta.objects.create(
            venta=venta, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario='100.25', estado='Llegó',
        )

        self.client.force_authenticate(self.agencia)
        self.assertEqual(self.client.get(f'/api/experiencias/{det_entregado.pk}/feedback/').status_code, 200)
        resp = self.client.post(
            f'/api/experiencias/{det_entregado.pk}/feedback/',
            {'puntuacion': 5, 'comentario': 'Excelente'},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.rating, Decimal('5.00'))

        self.assertEqual(
            self.client.post(f'/api/experiencias/{det_en_ruta.pk}/feedback/', {'puntuacion': 4}, format='json').status_code,
            400,
        )
        self.assertEqual(
            self.client.post(f'/api/experiencias/{det_entregado.pk}/feedback/', ['bad'], format='json').status_code,
            400,
        )

    def test_future_tour_rejected_past_tour_promoted_and_duplicate_rows_safe(self):
        hoy = fecha_de_hoy()
        venta_fut = Venta.objects.create(usuario=self.turista, total='200.50', estado='Completado', estado_pago='Pagado')
        det_fut = Detalles_Venta.objects.create(
            venta=venta_fut, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario='200.50', estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta_fut, fecha=hoy + timedelta(days=3), cantidad=1)

        venta_pas = Venta.objects.create(usuario=self.turista, total='200.50', estado='Completado', estado_pago='Pagado')
        det_pas = Detalles_Venta.objects.create(
            venta=venta_pas, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario='200.50', estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta_pas, fecha=hoy - timedelta(days=2), cantidad=1)

        self.client.force_authenticate(self.turista)
        self.assertEqual(
            self.client.post(f'/api/experiencias/{det_fut.pk}/feedback/', {'puntuacion': 5}, format='json').status_code,
            400,
        )
        resp1 = self.client.post(
            f'/api/experiencias/{det_pas.pk}/feedback/',
            {'puntuacion': 2, 'comentario': 'Inicial'},
            format='json',
        )
        self.assertEqual(resp1.status_code, 200)
        det_pas.refresh_from_db()
        self.assertEqual(det_pas.estado, 'Realizado')
        self.assertEqual(ExperienciaCalificacion.objects.filter(detalle_venta=det_pas).count(), 1)
        self.paquete.refresh_from_db()
        self.assertEqual(self.paquete.rating, Decimal('2.00'))

        resp2 = self.client.post(
            f'/api/experiencias/{det_pas.pk}/feedback/',
            {'puntuacion': 4, 'comentario': 'Actualizado'},
            format='json',
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(ExperienciaCalificacion.objects.filter(detalle_venta=det_pas).count(), 1)
        calificacion = ExperienciaCalificacion.objects.get(detalle_venta=det_pas)
        self.assertEqual(calificacion.puntuacion, 4)
        self.assertEqual(calificacion.comentario, 'Actualizado')
        self.paquete.refresh_from_db()
        self.assertEqual(self.paquete.rating, Decimal('4.00'))

    def test_legacy_duplicate_queryset_cleaned_safely(self):
        hoy = fecha_de_hoy()
        venta_dup = Venta.objects.create(usuario=self.turista, total='200.50', estado='Completado', estado_pago='Pagado')
        det_dup = Detalles_Venta.objects.create(
            venta=venta_dup, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario='200.50', estado='Realizado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=venta_dup, fecha=hoy - timedelta(days=2), cantidad=1)
        cal_keep = ExperienciaCalificacion.objects.create(detalle_venta=det_dup, puntuacion=2, comentario='Inicial')

        mock_qs = MagicMock()
        mock_qs.first.return_value = cal_keep
        mock_qs.count.return_value = 2
        mock_select = MagicMock()
        mock_select.filter.return_value.order_by.return_value = mock_qs

        self.client.force_authenticate(self.turista)
        with patch.object(ExperienciaCalificacion.objects, 'select_for_update', return_value=mock_select):
            resp = self.client.post(
                f'/api/experiencias/{det_dup.pk}/feedback/',
                {'puntuacion': 5, 'comentario': 'Consolidado'},
                format='json',
            )
        self.assertEqual(resp.status_code, 200)
        mock_qs.exclude.assert_called_once_with(pk=cal_keep.pk)
        mock_qs.exclude.return_value.delete.assert_called_once_with()
        cal_keep.refresh_from_db()
        self.assertEqual(cal_keep.puntuacion, 5)
        self.assertEqual(cal_keep.comentario, 'Consolidado')
        self.assertEqual(ExperienciaCalificacion.objects.filter(detalle_venta=det_dup).count(), 1)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class UploadZipAndExcelValidationTests(TestCase):
    def setUp(self):
        anterior_cloud = cloudinary.config().cloud_name
        anterior_secure = cloudinary.config().secure
        cloudinary.config(cloud_name='nube-de-prueba', secure=True)
        self.addCleanup(lambda: cloudinary.config(cloud_name=anterior_cloud, secure=anterior_secure))
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def _xlsx_file(self, rows, name='carga.xlsx'):
        wb = openpyxl.Workbook()
        ws = wb.active
        for r in rows:
            ws.append(r)
        buf = io.BytesIO()
        wb.save(buf)
        wb.close()
        return SimpleUploadedFile(
            name,
            buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )

    def test_product_serializer_rejects_svg_and_accepts_png(self):
        from .serializers_productos import ProductoSerializer
        bad_svg = SimpleUploadedFile('xss.svg', b'<svg onload="alert(1)"></svg>', content_type='image/svg+xml')
        ser_bad = ProductoSerializer(data={
            'nombre': 'Prod SVG', 'sku': 'SVG-1', 'stock': 1, 'precio': '100.00',
            'disponible': True, 'categorias': self.producto.categorias_id,
            'archivos_subidos': [bad_svg],
        })
        self.assertFalse(ser_bad.is_valid())

        good_png = SimpleUploadedFile('ok.png', _png_bytes(), content_type='image/png')
        ser_ok = ProductoSerializer(data={
            'nombre': 'Prod PNG', 'sku': 'PNG-1', 'stock': 1, 'precio': '100.00',
            'disponible': True, 'categorias': self.producto.categorias_id,
            'archivos_subidos': [good_png],
        })
        self.assertTrue(ser_ok.is_valid(), ser_ok.errors)

    def test_subir_evidencia_and_descargar_zip_bounded(self):
        from .models import ExperienciaEvidencia
        venta = Venta.objects.create(usuario=self.turista, total='200.50', estado='Completado', estado_pago='Pagado')
        det = Detalles_Venta.objects.create(
            venta=venta, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario='200.50', estado='Realizado',
        )

        self.client.force_authenticate(self.agencia)
        fake_png = SimpleUploadedFile('fake.png', b'%PDF-1.4\nfalso', content_type='image/png')
        self.assertEqual(
            self.client.post(f'/api/experiencias/{det.pk}/evidencia/', {'imagenes': [fake_png]}, format='multipart').status_code,
            400,
        )

        many_files = [SimpleUploadedFile(f'f{i}.png', _png_bytes(), content_type='image/png') for i in range(21)]
        self.assertEqual(
            self.client.post(f'/api/experiencias/{det.pk}/evidencia/', {'imagenes': many_files}, format='multipart').status_code,
            400,
        )

        good_png = SimpleUploadedFile('ev.png', _png_bytes(), content_type='image/png')
        res_obj = CloudinaryResource(public_id='prueba/ev_1', version='1', format='png', type='upload', resource_type='image')
        with patch('cloudinary.uploader.upload_resource', return_value=res_obj):
            ok_resp = self.client.post(
                f'/api/experiencias/{det.pk}/evidencia/',
                {'imagenes': [good_png]},
                format='multipart',
            )
        self.assertEqual(ok_resp.status_code, 201)
        self.assertEqual(ExperienciaEvidencia.objects.filter(detalle_venta=det).count(), 1)

        png_payload = _png_bytes()

        class DummyResp:
            status_code = 200
            headers = {'Content-Length': str(len(png_payload))}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def iter_content(self, chunk_size=65536):
                yield png_payload

        self.client.force_authenticate(self.turista)
        with patch('autenticacion.vistas_experiencias.requests.Session.get', return_value=DummyResp()):
            zip_resp = self.client.get(f'/api/experiencias/{det.pk}/zip/')
        self.assertEqual(zip_resp.status_code, 200)
        zip_bytes = b''.join(zip_resp.streaming_content)
        with zipfile.ZipFile(io.BytesIO(zip_bytes), 'r') as zf:
            self.assertIn('leeme.txt', zf.namelist())
            self.assertIn('foto_1.png', zf.namelist())

    def test_carga_masiva_productos_and_paquetes_hardening(self):
        call_command('seed_estandar_paquetes', verbosity=0)

        self.client.force_authenticate(self.proveedor)
        bad_xls = SimpleUploadedFile('legacy.xls', b'not-xlsx', content_type='application/vnd.ms-excel')
        self.assertEqual(
            self.client.post('/api/productos/carga-masiva/', {'archivo': bad_xls}, format='multipart').status_code,
            400,
        )

        fake_zip = io.BytesIO()
        with zipfile.ZipFile(fake_zip, 'w') as zf:
            zf.writestr('dummy.txt', 'no-ooxml')
        bad_xlsx = SimpleUploadedFile(
            'fake.xlsx',
            fake_zip.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        self.assertEqual(
            self.client.post('/api/productos/carga-masiva/', {'archivo': bad_xlsx}, format='multipart').status_code,
            400,
        )

        over_rows = [['nombre', 'sku', 'stock', 'precio', 'categoria_id']] + [
            [f'Prod {i}', f'SKU-{i}', 1, 1000, self.producto.categorias_id] for i in range(501)
        ]
        self.assertEqual(
            self.client.post('/api/productos/carga-masiva/', {'archivo': self._xlsx_file(over_rows)}, format='multipart').status_code,
            400,
        )

        bad_prod_rows = [
            ['nombre', 'sku', 'stock', 'precio', 'categoria_id'],
            ['', 'SKU-BAD1', 1, 1000, self.producto.categorias_id],
            ['Prod Zero', 'SKU-BAD2', 1, 0, self.producto.categorias_id],
        ]
        resp_bad_prod = self.client.post(
            '/api/productos/carga-masiva/',
            {'archivo': self._xlsx_file(bad_prod_rows)},
            format='multipart',
        )
        self.assertEqual(resp_bad_prod.status_code, 200)
        self.assertEqual(resp_bad_prod.data['creados'], 0)
        self.assertEqual(len(resp_bad_prod.data['errores']), 2)

        ok_prod_rows = [
            ['nombre', 'sku', 'stock', 'precio', 'categoria_id'],
            ['Hamaca Selva', 'HAM-100', 4, '45000.50', self.producto.categorias_id],
        ]
        resp_ok_prod = self.client.post(
            '/api/productos/carga-masiva/',
            {'archivo': self._xlsx_file(ok_prod_rows)},
            format='multipart',
        )
        self.assertEqual(resp_ok_prod.status_code, 200)
        self.assertEqual(resp_ok_prod.data['creados'], 1)
        self.assertTrue(Productos.objects.filter(sku='HAM-100', precio=Decimal('45000.50')).exists())

        self.client.force_authenticate(self.agencia)
        bad_pack_rows = [
            ['nombre', 'descripcion', 'precio', 'duracion', 'capacidad', 'tipo_paquete', 'ubicacion'],
            ['Tour Sin Modalidad', 'Desc', 120000, '1 día', 5, 'flexible', 'Leticia'],
        ]
        resp_bad_pack = self.client.post(
            '/api/pack/carga-masiva/',
            {'archivo': self._xlsx_file(bad_pack_rows)},
            format='multipart',
        )
        self.assertEqual(resp_bad_pack.status_code, 200)
        self.assertEqual(resp_bad_pack.data['creados'], 0)

        ok_pack_rows = [
            ['nombre', 'descripcion', 'precio', 'duracion', 'capacidad', 'tipo_paquete', 'ubicacion', 'modalidades_turismo'],
            ['Tour Naturaleza Carga', 'Desc válida', 150000, '2 días', 8, 'flexible', 'Leticia', 'naturaleza'],
        ]
        resp_ok_pack = self.client.post(
            '/api/pack/carga-masiva/',
            {'archivo': self._xlsx_file(ok_pack_rows)},
            format='multipart',
        )
        self.assertEqual(resp_ok_pack.status_code, 200)
        self.assertEqual(resp_ok_pack.data['creados'], 1)
        self.assertTrue(PaqueteTuristico.objects.filter(nombre='Tour Naturaleza Carga', modalidades_turismo=['naturaleza']).exists())

        resp_tpl_pack = self.client.get('/api/pack/carga-masiva/')
        self.assertEqual(resp_tpl_pack.status_code, 200)
        self.assertIn('spreadsheetml.sheet', resp_tpl_pack['Content-Type'])

        corrupted_ooxml = io.BytesIO()
        with zipfile.ZipFile(corrupted_ooxml, 'w') as zf:
            zf.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types/>')
            zf.writestr('xl/workbook.xml', b'<broken')
        corrupted_pack = SimpleUploadedFile(
            'corrupted_pack.xlsx',
            corrupted_ooxml.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        self.assertEqual(
            self.client.post('/api/pack/carga-masiva/', {'archivo': corrupted_pack}, format='multipart').status_code,
            400,
        )

        overflow_pack_rows = [
            ['nombre', 'descripcion', 'precio', 'duracion', 'capacidad', 'tipo_paquete', 'ubicacion', 'modalidades_turismo'],
            ['Tour Overflow Cupos', 'Desc válida', 150000, '2 días', 2147483648, 'flexible', 'Leticia', 'naturaleza'],
        ]
        resp_overflow_pack = self.client.post(
            '/api/pack/carga-masiva/',
            {'archivo': self._xlsx_file(overflow_pack_rows)},
            format='multipart',
        )
        self.assertEqual(resp_overflow_pack.status_code, 200)
        self.assertEqual(resp_overflow_pack.data['creados'], 0)
        self.assertEqual(len(resp_overflow_pack.data['errores']), 1)

        self.client.force_authenticate(self.proveedor)
        resp_tpl_prod = self.client.get('/api/productos/carga-masiva/')
        self.assertEqual(resp_tpl_prod.status_code, 200)
        self.assertIn('spreadsheetml.sheet', resp_tpl_prod['Content-Type'])

        corrupted_prod = SimpleUploadedFile(
            'corrupted_prod.xlsx',
            corrupted_ooxml.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        self.assertEqual(
            self.client.post('/api/productos/carga-masiva/', {'archivo': corrupted_prod}, format='multipart').status_code,
            400,
        )

        overflow_prod_rows = [
            ['nombre', 'sku', 'stock', 'precio', 'categoria_id'],
            ['Prod Overflow Stock', 'SKU-OVERFLOW', 2147483648, 1000, self.producto.categorias_id],
        ]
        resp_overflow_prod = self.client.post(
            '/api/productos/carga-masiva/',
            {'archivo': self._xlsx_file(overflow_prod_rows)},
            format='multipart',
        )
        self.assertEqual(resp_overflow_prod.status_code, 200)
        self.assertEqual(resp_overflow_prod.data['creados'], 0)
        self.assertEqual(len(resp_overflow_prod.data['errores']), 1)


@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, ALLOW_WITHDRAWALS=True,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class EndpointValidationAndCarryForwardTests(TestCase):
    def setUp(self):
        self.agencia, self.proveedor, self.turista, self.otro, self.producto, self.paquete = fixtures()
        self.client = APIClient()

    def test_dashboard_kpis_query_validation_and_bogota_trunc(self):
        self.client.force_authenticate(self.agencia)
        for bad_qs in ('months=abc', 'months=0', 'months=61', 'month=0', 'month=13', 'year=abc', 'year=1800'):
            self.assertEqual(self.client.get(f'/api/dashboard/stats/?{bad_qs}').status_code, 400)
        hoy = timezone.localdate()
        ok = self.client.get(f'/api/dashboard/stats/?months=6&month={hoy.month}&year={hoy.year}')
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(len(ok.data['monthly_chart_data']['labels']), 6)

    def test_postventa_five_business_days_return_window(self):
        venta = Venta.objects.create(usuario=self.turista, total='200.50', estado='Completado', estado_pago='Pagado')
        det_ok = Detalles_Venta.objects.create(
            venta=venta, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario='100.25', estado='Entregado',
            entregado_en=timezone.now() - timedelta(days=1),
        )
        det_vencido = Detalles_Venta.objects.create(
            venta=venta, producto=self.producto, paquete=None,
            cantidad=1, precio_unitario='100.25', estado='Entregado',
            entregado_en=timezone.now() - timedelta(days=10),
        )

        self.client.force_authenticate(self.turista)
        self.assertEqual(
            self.client.post('/api/mis-productos/devolucion/', {'id_detalle': det_vencido.pk}, format='json').status_code,
            400,
        )
        resp_ok = self.client.post('/api/mis-productos/devolucion/', {'id_detalle': det_ok.pk}, format='json')
        self.assertEqual(resp_ok.status_code, 200)
        self.assertEqual(resp_ok.data['estado'], 'Devuelto')

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_credentials_throttle_trusted_proxy_ip_extraction(self):
        from .throttles import CredentialsThrottle
        rf = RequestFactory()
        throttle = CredentialsThrottle()

        req_trusted = rf.post('/api/login/', REMOTE_ADDR='172.18.0.10', HTTP_X_FORWARDED_FOR='1.2.3.4, 198.51.100.20')
        self.assertEqual(throttle.get_ident(req_trusted), '198.51.100.20')

        for public_remote, expected_ident in (
            ('8.8.8.8', '8.8.8.8'),
            ('::ffff:8.8.8.8', '8.8.8.8'),
            ('203.0.113.5', '203.0.113.5'),
        ):
            req_public = rf.post('/api/login/', REMOTE_ADDR=public_remote, HTTP_X_FORWARDED_FOR='1.2.3.4')
            self.assertEqual(throttle.get_ident(req_public), expected_ident)

        req_bad_left = rf.post('/api/login/', REMOTE_ADDR='172.18.0.10', HTTP_X_FORWARDED_FOR='invalid, 198.51.100.20')
        self.assertEqual(throttle.get_ident(req_bad_left), '198.51.100.20')

        req_bad_right = rf.post('/api/login/', REMOTE_ADDR='172.18.0.10', HTTP_X_FORWARDED_FOR='1.2.3.4, invalid')
        self.assertEqual(throttle.get_ident(req_bad_right), '172.18.0.10')

        req_ipv6 = rf.post(
            '/api/login/',
            REMOTE_ADDR='::1',
            HTTP_X_FORWARDED_FOR='invalid, 2001:0db8:0000:0000:0000:0000:0000:0001',
        )
        self.assertEqual(throttle.get_ident(req_ipv6), '2001:db8::1')

        with override_settings(TRUSTED_PROXY_COUNT=0):
            req_zero = rf.post('/api/login/', REMOTE_ADDR='172.18.0.10', HTTP_X_FORWARDED_FOR='198.51.100.20')
            self.assertEqual(throttle.get_ident(req_zero), '172.18.0.10')

        with override_settings(TRUSTED_PROXY_COUNT=-1):
            req_neg = rf.post('/api/login/', REMOTE_ADDR='172.18.0.10', HTTP_X_FORWARDED_FOR='198.51.100.20')
            self.assertEqual(throttle.get_ident(req_neg), '172.18.0.10')

        with override_settings(TRUSTED_PROXY_COUNT=2):
            req_two_ok = rf.post(
                '/api/login/',
                REMOTE_ADDR='172.18.0.10',
                HTTP_X_FORWARDED_FOR='invalid, 198.51.100.20, 10.0.0.5',
            )
            self.assertEqual(throttle.get_ident(req_two_ok), '198.51.100.20')

            req_two_bad = rf.post(
                '/api/login/',
                REMOTE_ADDR='172.18.0.10',
                HTTP_X_FORWARDED_FOR='1.2.3.4, 198.51.100.20, invalid',
            )
            self.assertEqual(throttle.get_ident(req_two_bad), '172.18.0.10')

    def test_admin_login_post_throttled_while_get_unthrottled(self):
        for _ in range(5):
            self.client.post('/admin/login/', {'username': 'no-user', 'password': 'bad'})
        resp_429 = self.client.post('/admin/login/', {'username': 'no-user', 'password': 'bad'})
        self.assertEqual(resp_429.status_code, 429)
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)

    def test_refresh_token_throttled(self):
        for _ in range(30):
            resp = self.client.post('/api/token/refresh/', {'refresh': 'invalid'}, format='json')
            self.assertNotEqual(resp.status_code, 429)
        resp_429 = self.client.post('/api/token/refresh/', {'refresh': 'invalid'}, format='json')
        self.assertEqual(resp_429.status_code, 429)

    def test_non_dict_and_carry_forward_validations(self):
        self.assertEqual(self.client.post('/api/verificaremail/', ['bad'], format='json').status_code, 400)

        self.client.force_authenticate(self.turista)
        self.assertEqual(self.client.post('/api/confirmar-password/', ['bad'], format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/confirmar-password/', {'password': 123}, format='json').status_code, 400)

        for bad_fav in ({'producto': 2147483648}, {'producto': '²'}, {'producto': True}, ['bad']):
            self.assertEqual(self.client.post('/api/favoritos/', bad_fav, format='json').status_code, 400)

        self.client.force_authenticate(self.agencia)
        self.assertEqual(self.client.post('/api/createnewpack/', ['bad'], format='json').status_code, 400)
        self.assertEqual(self.client.put(f'/api/updatepack/{self.paquete.pk}/', ['bad'], format='json').status_code, 400)
        for bad_rep in (
            {'paquete_id': 1.5, 'mes': '2026-05'},
            {'paquete_id': 9999999999, 'mes': '2026-05'},
            {'paquete_id': self.paquete.pk, 'mes': '2026-13'},
            {'paquete_id': self.paquete.pk, 'fecha': 'bad-date'},
            {'paquete_id': self.paquete.pk, 'mes': '2026-05', 'formato': 123},
        ):
            self.assertEqual(self.client.post('/api/agencia/gestion-logistica/exportar/', bad_rep, format='json').status_code, 400)

        self.client.force_authenticate(self.proveedor)
        self.assertEqual(self.client.post('/api/productos/', ['bad'], format='json').status_code, 400)
        self.assertEqual(self.client.put(f'/api/productos/{self.producto.pk}/', ['bad'], format='json').status_code, 400)
        self.assertEqual(
            self.client.put(f'/api/productos/{self.producto.pk}/', {'imagenes_eliminar': [999999]}, format='json').status_code,
            200,
        )
        self.assertEqual(
            self.client.post('/api/proveedor/gestion-logistica/exportar/', {'paquete_id': 1.5, 'mes': '2026-05'}, format='json').status_code,
            400,
        )

        self.client.force_authenticate(self.turista)
        with override_settings(CHECKOUT_MODE='demo'):
            self.assertEqual(self.client.post('/api/venta/procesar/', ['bad'], format='json').status_code, 400)

        from .vistas_liquidacion import SolicitudRetiroSerializer
        self.assertFalse(SolicitudRetiroSerializer(data={
            'monto': '10.00',
            'metodo': 'transferencia_bancaria',
            'datos_bancarios': {
                'numero': '1' * 51,
                'cuenta': '123456',
                'titular': 'Titular',
                'banco': 'Banco',
                'tipo_cuenta': 'ahorros',
            },
        }).is_valid())
        self.assertFalse(SolicitudRetiroSerializer(data={
            'monto': '10.00',
            'metodo': 'nequi',
            'datos_bancarios': {
                'numero': '123',
                'cuenta': '٣' * 10,
                'titular': 'Titular',
            },
        }).is_valid())

    def test_anular_salida_skips_unpaid_legacy_rows(self):
        fecha_salida = timezone.localdate() + timedelta(days=5)
        v_pagada = Venta.objects.create(usuario=self.turista, total='200.50', estado='Completado', estado_pago='Pagado')
        det_pagado = Detalles_Venta.objects.create(
            venta=v_pagada, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario='200.50', estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=v_pagada, fecha=fecha_salida, cantidad=1)

        v_impaga = Venta.objects.create(usuario=self.otro, total='200.50', estado='Pendiente', estado_pago='Pendiente')
        det_impago = Detalles_Venta.objects.create(
            venta=v_impaga, producto=None, paquete=self.paquete,
            cantidad=1, precio_unitario='200.50', estado='Confirmado',
        )
        ReservaFecha.objects.create(paquete=self.paquete, venta=v_impaga, fecha=fecha_salida, cantidad=1)

        self.client.force_authenticate(self.agencia)
        resp = self.client.post(
            '/api/agencia/gestion-logistica/anular-salida/',
            {'paquete_id': self.paquete.pk, 'fecha': fecha_salida.isoformat()},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['reservas'], 1)
        det_pagado.refresh_from_db()
        det_impago.refresh_from_db()
        self.assertEqual(det_pagado.estado, 'Rechazado')
        self.assertEqual(det_impago.estado, 'Confirmado')


@override_settings(
    DEBUG=False,
    SECURE_SSL_REDIRECT=True,
    SESSION_COOKIE_SECURE=True,
    CSRF_COOKIE_SECURE=True,
    SECURE_HSTS_SECONDS=31536000,
    SECURE_HSTS_INCLUDE_SUBDOMAINS=True,
    SECURE_HSTS_PRELOAD=True,
    SECRET_KEY='test-deploy-secret-key-with-distinct-chars-0123456789-abcdef',
    ALLOWED_HOSTS=['testserver', 'apiamazoniaviva.workingdevs.tech'],
)
class DeploySecuritySettingsTests(TestCase):
    def test_deploy_security_checks_and_ssl_redirect(self):
        errores = checks.run_checks(tags=['security'], include_deployment_checks=True)
        self.assertEqual(errores, [])

        cliente = APIClient()
        self.assertEqual(cliente.get('/api/config/legal/').status_code, 301)
        self.assertEqual(cliente.get('/api/config/legal/', HTTP_X_FORWARDED_PROTO='https').status_code, 200)



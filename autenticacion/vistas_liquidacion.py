"""
Vistas para el módulo de Liquidación / Billetera Virtual.
Aplica a roles: agencia y proveedor.

Endpoints:
  GET  api/liquidacion/saldos/        → resumen de saldo
  POST api/liquidacion/solicitar-retiro/ → solicitar retiro
  GET  api/liquidacion/movimientos/   → historial paginado
  GET  api/liquidacion/exportar/      → descarga CSV
"""

import csv
import io
from datetime import date
from decimal import Decimal
from xml.sax.saxutils import escape

from django.http import HttpResponse
from django.db.models import Sum, Q
from django.db import transaction
from django.conf import settings
from uuid import uuid4
from rest_framework.exceptions import ValidationError
from rest_framework import serializers
from .permissions import IsEmpresa
from django.utils import timezone
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from .schemas import RetiroRespuestaSerializer
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

from .models import Venta, Detalles_Venta, Agencia, Proveedor, Productos, PaqueteTuristico, SolicitudRetiro, Usuario, CambioEstadoRetiro

# ─── Tasa de comisión de la plataforma (%) ────────────────────────────────────
COMISION_PLATAFORMA = Decimal("8.00")   # 8 % sobre ventas brutas

ESTADOS_DISPONIBLES = ["Entregado", "Realizado", "Completado"]
ESTADOS_PENDIENTES = [
    "Confirmado",
    "Enviado",
    "En Tránsito",
    "Llegó",
    "Pendiente de Empaque",
    "Procesando",
    "Pendiente",
]
ESTADOS_REEMBOLSO = ["Cancelado", "Reembolsado", "Devuelto", "Rechazado", "Reembolso"]


def _safe_cell(val):
    if isinstance(val, str) and val.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{val}"
    return val


def _get_user_item_info(user):
    """Devuelve la empresa, rol e IDs de sus productos/paquetes."""
    try:
        agencia = Agencia.objects.get(pk=user.pk)
        ids = list(PaqueteTuristico.objects.filter(agencia=agencia).values_list('id', flat=True))
        return agencia, "agencia", ids
    except Agencia.DoesNotExist:
        pass
    try:
        proveedor = Proveedor.objects.get(pk=user.pk)
        ids = list(Productos.objects.filter(proveedor=proveedor).values_list('id', flat=True))
        return proveedor, "proveedor", ids
    except Proveedor.DoesNotExist:
        pass
    return None, None, []


def _calcular_saldos(user):
    """
    Calcula los saldos reales de la billetera virtual.
    """
    empresa, rol, item_ids = _get_user_item_info(user)
    retiros_pagados = (
        SolicitudRetiro.objects.filter(usuario=user, estado='Pagado')
        .aggregate(total=Sum('monto'))['total']
        or Decimal('0')
    )
    if not empresa or not item_ids:
        return {
            "saldo_total": Decimal('0'),
            "saldo_comprometido": Decimal('0'),
            "saldo_por_recuperar": Decimal('0'),
            "saldo_disponible": Decimal('0'),
            "saldo_pendiente": Decimal('0'),
            "retiros_realizados": retiros_pagados,
            "bruto_total": 0.0,
            "comision_total": 0.0,
            "comision_porcentaje": float(COMISION_PLATAFORMA),
            "desglose_comision": {
                "porcentaje": float(COMISION_PLATAFORMA),
                "descripcion": "Comisión de plataforma Amazonia Viva (8%)",
                "sobre_completado": 0.0,
                "sobre_pendiente": 0.0,
                "total": 0.0,
            },
            "metodos_retiro": _get_metodos_default(),
        }

    # Filtrar ítems que pertenecen a esta empresa
    qs_items = Detalles_Venta.objects.filter(venta__estado_pago='Pagado')
    if rol == "agencia":
        qs_items = qs_items.filter(paquete__in=item_ids)
    else:
        qs_items = qs_items.filter(producto__in=item_ids)

    # Cálculo por estado
    bruto_completado = Decimal("0")
    bruto_pendiente = Decimal("0")

    for item in qs_items:
        valor = Decimal(str(item.cantidad)) * Decimal(str(item.precio_unitario))
        if item.estado in ESTADOS_DISPONIBLES:
            bruto_completado += valor
        elif item.estado in ESTADOS_PENDIENTES:
            bruto_pendiente += valor

    comision_completado = (bruto_completado * COMISION_PLATAFORMA / 100).quantize(Decimal("0.01"))
    comision_pendiente = (bruto_pendiente * COMISION_PLATAFORMA / 100).quantize(Decimal("0.01"))

    neto_completado = bruto_completado - comision_completado
    neto_pendiente = bruto_pendiente - comision_pendiente
    comprometido = SolicitudRetiro.objects.filter(usuario=user, estado__in=['Pendiente', 'Procesando', 'Pagado']).aggregate(total=Sum('monto'))['total'] or Decimal('0')
    deuda = max(Decimal('0'), comprometido - neto_completado)
    neto_completado = max(Decimal('0'), neto_completado - comprometido)
    saldo_total = neto_completado + neto_pendiente

    return {
        "saldo_total": saldo_total,
        "saldo_comprometido": comprometido,
        "saldo_por_recuperar": deuda,
        "saldo_disponible": neto_completado,
        "saldo_pendiente": neto_pendiente,
        "retiros_realizados": retiros_pagados,
        "bruto_total": float(bruto_completado + bruto_pendiente),
        "comision_total": float(comision_completado + comision_pendiente),
        "comision_porcentaje": float(COMISION_PLATAFORMA),
        "desglose_comision": {
            "porcentaje": float(COMISION_PLATAFORMA),
            "descripcion": "Comisión de plataforma Amazonia Viva (8%)",
            "sobre_completado": float(comision_completado),
            "sobre_pendiente": float(comision_pendiente),
            "total": float(comision_completado + comision_pendiente),
        },
        "metodos_retiro": _get_metodos_default(),
    }


def _get_metodos_default():
    return [
        {"id": "transferencia_bancaria", "nombre": "Transferencia Bancaria",
         "descripcion": "3-5 días hábiles", "icono": "bank"},
        {"id": "nequi", "nombre": "Nequi",
         "descripcion": "Inmediato", "icono": "mobile"},
        {"id": "daviplata", "nombre": "Daviplata",
         "descripcion": "Inmediato", "icono": "mobile"},
    ]


def _parse_fechas_filtro(request):
    raw_desde = request.query_params.get("fecha_desde")
    raw_hasta = request.query_params.get("fecha_hasta")
    fecha_desde = None
    fecha_hasta = None
    try:
        if raw_desde is not None and str(raw_desde).strip() != "":
            fecha_desde = date.fromisoformat(str(raw_desde).strip())
        if raw_hasta is not None and str(raw_hasta).strip() != "":
            fecha_hasta = date.fromisoformat(str(raw_hasta).strip())
    except (ValueError, TypeError):
        raise ValidationError({"error": "Formato de fecha inválido (YYYY-MM-DD)."})
    if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
        raise ValidationError({"error": "El rango de fechas es inválido (fecha_desde > fecha_hasta)."})
    return fecha_desde, fecha_hasta


def _build_movimientos(user, page=1, page_size=15, filtro_tipo=None,
                        filtro_fecha_desde=None, filtro_fecha_hasta=None):
    """
    Construye el historial de movimientos filtrado por los ítems del usuario.
    """
    page = max(1, int(page))
    page_size = max(1, int(page_size))
    empresa, rol, item_ids = _get_user_item_info(user)
    if not empresa or not item_ids:
        return {"movimientos": [], "pagination": {"page": page, "page_size": page_size, "total_count": 0, "total_pages": 1}}

    # Filtramos ventas que contengan ítems de este usuario
    if rol == "agencia":
        qs_items = Detalles_Venta.objects.filter(paquete__in=item_ids, venta__estado_pago='Pagado')
    else:
        qs_items = Detalles_Venta.objects.filter(producto__in=item_ids, venta__estado_pago='Pagado')

    # IDs de ventas involucradas
    venta_ids = qs_items.values_list('venta_id', flat=True).distinct()
    qs_ventas = Venta.objects.filter(id__in=venta_ids).order_by("-fecha")

    if filtro_fecha_desde:
        qs_ventas = qs_ventas.filter(fecha__date__gte=filtro_fecha_desde)
    if filtro_fecha_hasta:
        qs_ventas = qs_ventas.filter(fecha__date__lte=filtro_fecha_hasta)

    # Filtramos estados en BD que correspondan al tipo
    if filtro_tipo and filtro_tipo != "todos":
        items_por_tipo = qs_items.filter(estado__in=_get_estados_por_tipo(filtro_tipo))
        v_ids = items_por_tipo.values_list('venta_id', flat=True).distinct()
        qs_ventas = qs_ventas.filter(id__in=v_ids)

    total_count = qs_ventas.count()
    total_pages = max(1, (total_count + page_size - 1) // page_size)
    offset = (page - 1) * page_size
    ventas_page = qs_ventas[offset: offset + page_size]

    movimientos = []
    for v in ventas_page:
        # Calcular el total solo para los ítems de ESTA empresa en ESTA venta
        res_items = qs_items.filter(venta=v).order_by('id')
        if filtro_tipo and filtro_tipo != "todos":
            res_items = res_items.filter(estado__in=_get_estados_por_tipo(filtro_tipo))

        if not res_items.exists():
            continue

        bruto = sum(Decimal(str(i.cantidad)) * Decimal(str(i.precio_unitario)) for i in res_items)
        comision = (bruto * COMISION_PLATAFORMA / 100).quantize(Decimal("0.01"))
        neto = bruto - comision

        # Tomamos el estado del primer ítem como representativo del movimiento
        estado_item = res_items.first().estado
        tipo = _tipo_movimiento(estado_item)

        movimientos.append({
            "id": v.id,
            "fecha": timezone.localtime(v.fecha).isoformat(),
            "concepto": f"Venta #{v.id} — {res_items.count()} ítem(s) propios",
            "tipo": tipo,
            "estado": estado_item,
            "monto_bruto": float(bruto),
            "comision": float(comision),
            "monto_neto": float(neto),
            "referencia": f"VTA-{v.id:06d}",
        })

    return {
        "movimientos": movimientos,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_count": total_count,
            "total_pages": total_pages,
        },
    }


def _get_estados_por_tipo(tipo):
    if tipo == "ingreso":
        return ESTADOS_DISPONIBLES
    if tipo == "reembolso":
        return ESTADOS_REEMBOLSO
    if tipo == "pendiente":
        return ESTADOS_PENDIENTES
    return []


def _tipo_movimiento(estado):
    if estado in ESTADOS_DISPONIBLES:
        return "ingreso"
    if estado in ESTADOS_REEMBOLSO:
        return "reembolso"
    if estado in ESTADOS_PENDIENTES:
        return "pendiente"
    return "pendiente"


def _concepto_venta(venta):
    """Genera un texto de concepto legible para la venta."""
    try:
        detalles = venta.detalles_venta.all()
        if detalles.exists():
            return f"Venta #{venta.id} — {detalles.count()} ítem(s)"
    except Exception:
        pass
    return f"Transacción #{venta.id}"


# ══════════════════════════════════════════════════════════════════════════════
# VISTAS
# ══════════════════════════════════════════════════════════════════════════════

class LiquidacionSaldosView(APIView):
    """GET /api/liquidacion/saldos/ — Resumen de saldo de la billetera."""
    permission_classes = [IsEmpresa]

    def get(self, request):
        saldos = _calcular_saldos(request.user)
        if saldos is None:
            return Response(
                {"error": "Este endpoint es exclusivo para agencias y proveedores."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(saldos)


class SolicitudRetiroSerializer(serializers.Serializer):
    monto = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))
    metodo = serializers.ChoiceField(choices=['transferencia_bancaria', 'nequi', 'daviplata'])
    datos_bancarios = serializers.DictField(
        child=serializers.CharField(max_length=150, allow_blank=True),
        allow_empty=False,
    )

    def validate(self, attrs):
        datos = {k: str(v).strip() for k, v in attrs['datos_bancarios'].items()}
        requeridos = ['cuenta', 'titular', 'numero']
        if attrs['metodo'] == 'transferencia_bancaria':
            requeridos += ['banco', 'tipo_cuenta']
        if any(not datos.get(k) for k in requeridos):
            raise ValidationError({'datos_bancarios': 'Complete los datos del destinatario.'})
        if len(datos['numero']) > 50 or len(datos['cuenta']) > 100 or len(datos['titular']) > 150:
            raise ValidationError({'datos_bancarios': 'Los datos del destinatario superan la longitud máxima permitida.'})
        if attrs['metodo'] != 'transferencia_bancaria' and (
            not (datos['cuenta'].isascii() and datos['cuenta'].isdigit()) or len(datos['cuenta']) != 10
        ):
            raise ValidationError({'datos_bancarios': 'La billetera requiere un celular de 10 dígitos.'})
        if attrs['metodo'] == 'transferencia_bancaria':
            if len(datos['banco']) > 100 or len(datos['tipo_cuenta']) > 50:
                raise ValidationError({'datos_bancarios': 'El banco o tipo de cuenta supera la longitud máxima permitida.'})
            if datos['tipo_cuenta'] not in ['ahorros', 'corriente']:
                raise ValidationError({'datos_bancarios': 'Tipo de cuenta inválido.'})
        attrs['datos_bancarios'] = datos
        return attrs


class SolicitarRetiroView(APIView):
    permission_classes = [IsEmpresa]

    @extend_schema(request=SolicitudRetiroSerializer, responses={201: RetiroRespuestaSerializer}, description='Reserva saldo pagado y completado bajo bloqueo del titular. Requiere ALLOW_WITHDRAWALS=true.')
    def post(self, request):
        if not settings.ALLOW_WITHDRAWALS:
            return Response({'error': 'Los retiros están suspendidos.'}, status=503)
        serializer = SolicitudRetiroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        with transaction.atomic():
            Usuario.objects.select_for_update().get(pk=request.user.pk)
            disponible = _calcular_saldos(request.user)['saldo_disponible']
            if data['monto'] > Decimal(str(disponible)):
                raise ValidationError({'error': 'Saldo insuficiente.'})
            datos = data['datos_bancarios']
            solicitud = SolicitudRetiro.objects.create(
                usuario=request.user,
                monto=data['monto'],
                metodo=data['metodo'],
                banco=datos.get('banco', ''),
                cuenta=datos['cuenta'],
                tipo_cuenta=datos.get('tipo_cuenta', ''),
                titular=datos['titular'],
                numero_documento=datos['numero'],
                referencia=f'RET-{uuid4()}',
                estado='Pendiente',
            )
            CambioEstadoRetiro.objects.create(solicitud=solicitud, anterior='', nuevo='Pendiente', actor=request.user)
        return Response(
            {
                'mensaje': 'Solicitud registrada.',
                'referencia': solicitud.referencia,
                'monto': str(solicitud.monto),
                'metodo': solicitud.metodo,
                'estado': solicitud.estado,
                'fecha_solicitud': timezone.localtime(solicitud.fecha_solicitud).isoformat(),
                'estimado': _tiempo_estimado(solicitud.metodo),
            },
            status=201,
        )


class RetirosView(APIView):
    """GET /api/liquidacion/retiros/ — Historial de retiros."""
    permission_classes = [IsEmpresa]

    def get(self, request):
        retiros = SolicitudRetiro.objects.filter(usuario=request.user).order_by("-fecha_solicitud")
        data = [
            {
                "id": r.id,
                "monto": float(r.monto),
                "metodo": r.metodo,
                "referencia": r.referencia,
                "estado": r.estado,
                "fecha": timezone.localtime(r.fecha_solicitud).isoformat(),
                "banco": r.banco,
                "cuenta": r.cuenta,
            }
            for r in retiros
        ]
        return Response(data)


def _tiempo_estimado(metodo):
    tiempos = {
        "transferencia_bancaria": "3-5 días hábiles",
        "nequi": "Inmediato (máx. 2 horas)",
        "daviplata": "Inmediato (máx. 2 horas)",
    }
    return tiempos.get(metodo, "3-5 días hábiles")


class MovimientosView(APIView):
    """GET /api/liquidacion/movimientos/ — Historial de movimientos paginado."""
    permission_classes = [IsEmpresa]

    def get(self, request):
        try:
            page = int(request.query_params.get("page", 1))
            page_size = int(request.query_params.get("page_size", 15))
        except (ValueError, TypeError):
            raise ValidationError({"error": "Parámetros de paginación inválidos."})
        if page < 1 or page_size < 1 or page_size > 100:
            raise ValidationError({"error": "Parámetros de paginación inválidos."})

        filtro_tipo = request.query_params.get("tipo", "todos")
        fecha_desde, fecha_hasta = _parse_fechas_filtro(request)

        data = _build_movimientos(
            user=request.user,
            page=page,
            page_size=page_size,
            filtro_tipo=filtro_tipo,
            filtro_fecha_desde=fecha_desde,
            filtro_fecha_hasta=fecha_hasta,
        )
        return Response(data)


class ExportarMovimientosView(APIView):
    """GET /api/liquidacion/exportar/ — Exportar historial en formato CSV, XLS o PDF."""
    permission_classes = [IsEmpresa]

    def get(self, request):
        filtro_tipo = request.query_params.get("tipo", "todos")
        fecha_desde, fecha_hasta = _parse_fechas_filtro(request)
        formato = request.query_params.get("formato", "csv").lower()

        # Traemos todos sin paginación
        data = _build_movimientos(
            user=request.user,
            page=1,
            page_size=10000,
            filtro_tipo=filtro_tipo,
            filtro_fecha_desde=fecha_desde,
            filtro_fecha_hasta=fecha_hasta,
        )

        empresa, rol, _ = _get_user_item_info(request.user)
        nombre_empresa = "Empresa"
        if empresa:
            if rol == "agencia":
                nombre_empresa = (
                    getattr(empresa, 'nombre_agencia', None)
                    or request.user.first_name
                    or request.user.username
                    or 'Agencia Sin Nombre'
                )
            else:
                nombre_empresa = (
                    getattr(empresa, 'nombre_empresa', None)
                    or request.user.first_name
                    or request.user.username
                    or 'Proveedor Sin Nombre'
                )

        if formato == "xls" or formato == "excel":
            return self._exportar_xls(data, nombre_empresa)
        elif formato == "pdf":
            return self._exportar_pdf(data, nombre_empresa)
        else:
            return self._exportar_csv(data)

    def _exportar_csv(self, data):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Referencia", "Fecha", "Concepto", "Tipo", "Estado",
            "Monto Bruto (COP)", "Comisión Plataforma (COP)", "Monto Neto (COP)"
        ])
        for m in data["movimientos"]:
            writer.writerow([
                _safe_cell(m["referencia"]),
                _safe_cell(m["fecha"]),
                _safe_cell(m["concepto"]),
                _safe_cell(m["tipo"].capitalize()),
                _safe_cell(m["estado"]),
                m["monto_bruto"],
                m["comision"],
                m["monto_neto"],
            ])

        # Totales
        movs = data["movimientos"]
        writer.writerow([])
        writer.writerow(["TOTALES", "", "", "", "",
                         sum(m['monto_bruto'] for m in movs),
                         sum(m['comision'] for m in movs),
                         sum(m['monto_neto'] for m in movs)])

        filename = f"movimientos_{timezone.localtime().strftime('%Y%m%d_%H%M%S')}.csv"
        response = HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response.content = b"\xef\xbb\xbf" + response.content  # BOM
        return response

    def _exportar_xls(self, data, nombre_empresa):
        wb = Workbook()
        ws = wb.active
        ws.title = "Movimientos Financieros"

        # Título
        ws.merge_cells('A1:H1')
        ws['A1'] = _safe_cell(f"Reporte de Movimientos - {nombre_empresa}")
        ws['A1'].font = Font(size=14, bold=True, color="10B981")
        ws['A1'].alignment = Alignment(horizontal='center')

        # Encabezados
        headers = ["Referencia", "Fecha", "Concepto", "Tipo", "Estado", "Bruto (COP)", "Comisión (COP)", "Neto (COP)"]
        ws.append(headers)
        header_fill = PatternFill(start_color="10B981", end_color="10B981", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")

        for cell in ws[2]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')

        # Datos
        for m in data["movimientos"]:
            ws.append([
                _safe_cell(m["referencia"]),
                _safe_cell(m["fecha"][:10]),
                _safe_cell(m["concepto"]),
                _safe_cell(m["tipo"].capitalize()),
                _safe_cell(m["estado"]),
                m["monto_bruto"],
                m["comision"],
                m["monto_neto"],
            ])

        # Totales
        start_row = 3
        last_row = start_row + len(data["movimientos"])
        ws.append([])
        totals_row = last_row + 1
        ws.cell(row=totals_row, column=1, value="TOTALES").font = Font(bold=True)
        ws.cell(row=totals_row, column=6, value=sum(m['monto_bruto'] for m in data["movimientos"])).font = Font(bold=True)
        ws.cell(row=totals_row, column=7, value=sum(m['comision'] for m in data["movimientos"])).font = Font(bold=True)
        ws.cell(row=totals_row, column=8, value=sum(m['monto_neto'] for m in data["movimientos"])).font = Font(bold=True)

        # Ajuste de columnas
        for i in range(1, 9):
            ws.column_dimensions[get_column_letter(i)].width = 18

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"movimientos_{timezone.localtime().strftime('%Y%m%d_%H%M%S')}.xlsx"
        response = HttpResponse(output.read(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    def _exportar_pdf(self, data, nombre_empresa):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
        styles = getSampleStyleSheet()
        elements = []

        # Título
        elements.append(Paragraph("<font size=16 color='#10B981'><b>Amazonia Viva - Liquidación</b></font>", styles['Title']))
        elements.append(Paragraph(f"<b>Empresa:</b> {escape(str(nombre_empresa))}", styles['Normal']))
        elements.append(Paragraph(f"<b>Fecha de reporte:</b> {timezone.localtime().strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
        elements.append(Spacer(1, 20))

        # Tabla
        table_data = [["Ref", "Fecha", "Concepto", "Tipo", "Estado", "Bruto", "Comisión", "Neto"]]
        for m in data["movimientos"]:
            table_data.append([
                m["referencia"], m["fecha"][:10], Paragraph(escape(str(m["concepto"])), styles['Normal']),
                m["tipo"], m["estado"], f"${m['monto_bruto']:,.0f}", f"${m['comision']:,.0f}", f"${m['monto_neto']:,.0f}"
            ])

        # Fila de totales
        movs = data["movimientos"]
        table_data.append(["TOTALES", "", "", "", "",
                           f"${sum(m['monto_bruto'] for m in movs):,.0f}",
                           f"${sum(m['comision'] for m in movs):,.0f}",
                           f"${sum(m['monto_neto'] for m in movs):,.0f}"])

        table = Table(table_data, colWidths=[80, 70, 180, 60, 80, 80, 80, 80])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#10B981")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (2, 1), (2, -1), 'LEFT'),  # Concepto alineado a la izquierda
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),  # Totales en negrita
        ]))
        elements.append(table)

        doc.build(elements)
        buffer.seek(0)

        filename = f"movimientos_{timezone.localtime().strftime('%Y%m%d_%H%M%S')}.pdf"
        response = HttpResponse(buffer.read(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

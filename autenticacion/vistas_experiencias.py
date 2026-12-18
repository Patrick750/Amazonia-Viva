import logging
import tempfile
import zipfile
from urllib.parse import urlsplit
import requests
from django.conf import settings
from django.db import transaction
from django.db.models import Avg
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Detalles_Venta, ExperienciaCalificacion, ExperienciaEvidencia, PaqueteTuristico, Productos
from .permissions import IsAgencia, IsComprador, IsTurista
from .serializers import ExperienciaCalificacionSerializer, ExperienciaEvidenciaSerializer
from .uploads import validar_archivo_imagen
from .vistas_recorridos import fecha_de_hoy

logger = logging.getLogger('autenticacion')

ESTADOS_CALIFICACION_EXCLUIDOS = ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto', 'Pendiente de Pago')
MAX_EVIDENCIAS_POR_CARGA = 20
MAX_EVIDENCIAS_ZIP = 50
MAX_EVIDENCIA_IMAGE_BYTES = 20 * 1024 * 1024
MAX_ZIP_TOTAL_BYTES = 100 * 1024 * 1024


def _url_evidencia_permitida(url):
    if not url or not isinstance(url, str):
        return False
    parsed = urlsplit(url.strip())
    esquemas = ('https', 'http') if settings.DEBUG else ('https',)
    if parsed.scheme not in esquemas:
        return False
    host = (parsed.hostname or '').lower()
    return host == 'res.cloudinary.com' or host.endswith('.cloudinary.com')


class ExperienciasDashboardView(APIView):
    permission_classes = [IsAgencia]

    def get(self, request):
        user = request.user
        mis_paquetes_ids = PaqueteTuristico.objects.filter(agencia_id=user.id).values_list('id', flat=True)
        
        # Automatización: Finalizar tours cuya fecha haya pasado
        hoy = fecha_de_hoy()  # día de Colombia, no el UTC del servidor
        from .models import ReservaFecha
        
        pendientes_actualizar = Detalles_Venta.objects.filter(
            paquete__in=mis_paquetes_ids,
            venta__estado_pago='Pagado',
            estado='Confirmado'
        )
        for det_up in pendientes_actualizar:
            res_up = ReservaFecha.objects.filter(venta=det_up.venta, paquete_id=det_up.paquete_id).first()
            if res_up and res_up.fecha < hoy:
                det_up.estado = 'Realizado'
                det_up.save()

        # Obtener todos los detalles de nuevo tras la actualización
        detalles = Detalles_Venta.objects.filter(
            paquete__in=mis_paquetes_ids,
            venta__estado_pago='Pagado',
            estado__in=['Confirmado', 'Realizado']
        ).select_related('venta', 'venta__usuario', 'paquete').order_by('-venta__fecha')
        
        # Grupos por (paquete, fecha)
        grupos = {}
        for det in detalles:
            reserva = ReservaFecha.objects.filter(venta=det.venta, paquete_id=det.paquete_id).first()
            fecha_val = reserva.fecha if reserva else timezone.localdate(det.venta.fecha)
            fecha_key = str(fecha_val)
            
            key = (det.paquete_id, fecha_key)
            if key not in grupos:
                paquete_obj = det.paquete
                grupos[key] = {
                    'id': f"{det.paquete_id}-{fecha_key}",
                    'tour_id': det.paquete_id,
                    'tour': paquete_obj.nombre if paquete_obj else "Desconocido",
                    'fecha': fecha_key,
                    'personas': 0,
                    'estado': 'Realizado', # Default y se degrada si hay pendientes
                    'evidencias_count': 0,
                    'imagenes': [],
                    'leader_id': det.id, # ID para asociar fotos del tour
                    'turistas': []
                }
            
            g = grupos[key]
            g['personas'] += det.cantidad
            
            # Recopilar evidencias
            for ev in det.evidencias.all():
                g['imagenes'].append({
                    'id': ev.id,
                    'url': ev.imagen.url,
                    'fecha': timezone.localtime(ev.fecha_subida).strftime("%Y-%m-%d %H:%M")
                })
                g['evidencias_count'] += 1
            
            if det.estado == 'Confirmado':
                g['estado'] = 'Confirmado'
                
            # Agregar turista al listado interno
            calif = det.calificacion.first()
            
            # Buscar identificación en novedades_turistas si existe
            identificacion = "N/A"
            if det.venta.novedades_turistas and isinstance(det.venta.novedades_turistas, list):
                # El primer viajero suele ser el que coincide con el usuario si no hay detalle por pasajero
                identificacion = det.venta.novedades_turistas[0].get('num_doc', 'N/A')

            g['turistas'].append({
                'id': det.id,
                'nombre': f"{det.venta.usuario.first_name} {det.venta.usuario.last_name}".strip() or det.venta.usuario.username,
                'identificacion': identificacion,
                'estado': det.estado,
                'rating': calif.puntuacion if calif else None
            })

        lista_registro = list(grupos.values())
        
        # Métricas basadas en grupos
        metrics = {
            'total': len(lista_registro),
            'completadas': sum(1 for g in lista_registro if g['estado'] == 'Realizado'),
            'pendientes': sum(1 for g in lista_registro if g['estado'] == 'Confirmado')
        }
            
        return Response({
            'metrics': metrics,
            'registro': lista_registro
        })

class SubirEvidenciaView(APIView):
    permission_classes = [IsAgencia]
    parser_classes = [MultiPartParser]

    def post(self, request, pk):
        detalle = get_object_or_404(Detalles_Venta.objects.select_related('venta'), pk=pk)
        if not detalle.paquete_id or not PaqueteTuristico.objects.filter(pk=detalle.paquete_id, agencia_id=request.user.pk).exists():
            raise PermissionDenied('La evidencia pertenece a otra agencia.')
        if detalle.venta.estado_pago != 'Pagado' or detalle.estado not in ('Confirmado', 'Realizado'):
            raise ValidationError({'error': 'Solo puedes subir evidencias de reservas pagadas y activas.'})

        archivos = request.FILES.getlist('imagenes')
        if not archivos:
            return Response({'error': 'No se proporcionaron imágenes.'}, status=status.HTTP_400_BAD_REQUEST)
        if len(archivos) > MAX_EVIDENCIAS_POR_CARGA:
            return Response(
                {'error': f'Máximo {MAX_EVIDENCIAS_POR_CARGA} imágenes por carga.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for archivo in archivos:
            validar_archivo_imagen(archivo)

        creados = []
        with transaction.atomic():
            for archivo in archivos:
                evidencia = ExperienciaEvidencia.objects.create(
                    detalle_venta=detalle,
                    imagen=archivo,
                )
                creados.append(evidencia.imagen.url)

        return Response({
            'mensaje': f'{len(creados)} evidencias subidas correctamente',
            'urls': creados
        }, status=status.HTTP_201_CREATED)


class DetalleFeedbackView(APIView):
    """Vista para que el comprador (turista o agencia) vea las fotos y califique"""
    permission_classes = [IsComprador]

    def get(self, request, pk):
        detalle = get_object_or_404(
            Detalles_Venta.objects.select_related('paquete', 'producto', 'venta'),
            pk=pk,
            venta__usuario=request.user,
            venta__estado_pago='Pagado',
        )
        if detalle.estado in ESTADOS_CALIFICACION_EXCLUIDOS:
            raise ValidationError({'error': 'Esta compra no admite calificaciones.'})

        evidencias = detalle.evidencias.all()
        calificacion = detalle.calificacion.order_by('-id').first()
        paquete_obj = detalle.paquete
        nombre_item = (
            paquete_obj.nombre
            if paquete_obj
            else (detalle.producto.nombre if detalle.producto else "Experiencia")
        )

        return Response({
            'tour_nombre': nombre_item,
            'evidencias': ExperienciaEvidenciaSerializer(evidencias, many=True).data,
            'calificacion': ExperienciaCalificacionSerializer(calificacion).data if calificacion else None
        })

    def post(self, request, pk):
        if not isinstance(request.data, dict):
            raise ValidationError({'error': 'Formato de solicitud inválido.'})

        puntuacion = request.data.get('puntuacion')
        comentario = request.data.get('comentario', '')
        if isinstance(puntuacion, bool) or not isinstance(puntuacion, int) or not 1 <= puntuacion <= 5:
            raise ValidationError({'error': 'Puntuación entre 1 y 5.'})
        if comentario is None:
            comentario = ''
        if not isinstance(comentario, str):
            raise ValidationError({'error': 'El comentario debe ser texto válido.'})
        comentario = comentario.strip()
        if len(comentario) > 2000:
            raise ValidationError({'error': 'El comentario no puede superar los 2000 caracteres.'})

        from .models import ReservaFecha

        with transaction.atomic():
            detalle = get_object_or_404(
                Detalles_Venta.objects.select_for_update().select_related('venta', 'paquete', 'producto'),
                pk=pk,
                venta__usuario=request.user,
                venta__estado_pago='Pagado',
            )
            if detalle.estado in ESTADOS_CALIFICACION_EXCLUIDOS:
                raise ValidationError({'error': 'Solo puedes calificar compras pagadas y activas.'})

            if detalle.paquete_id:
                if detalle.estado == 'Confirmado':
                    reserva = ReservaFecha.objects.filter(venta=detalle.venta, paquete_id=detalle.paquete_id).first()
                    fecha_act = reserva.fecha if reserva else detalle.paquete.fecha_realizacion
                    if fecha_act and fecha_act < fecha_de_hoy():
                        detalle.estado = 'Realizado'
                        detalle.save(update_fields=['estado'])
                if detalle.estado != 'Realizado':
                    raise ValidationError({'error': 'Solo puedes calificar experiencias ya realizadas y pagadas.'})
            elif detalle.producto_id:
                if detalle.estado != 'Entregado':
                    raise ValidationError({'error': 'Solo puedes calificar productos entregados y pagados.'})
            else:
                raise ValidationError({'error': 'Detalle sin artículo asociado.'})

            qs = ExperienciaCalificacion.objects.select_for_update().filter(detalle_venta=detalle).order_by('-id')
            calificacion = qs.first()
            if calificacion:
                calificacion.puntuacion = puntuacion
                calificacion.comentario = comentario
                calificacion.save(update_fields=['puntuacion', 'comentario'])
                if qs.count() > 1:
                    qs.exclude(pk=calificacion.pk).delete()
            else:
                ExperienciaCalificacion.objects.create(
                    detalle_venta=detalle,
                    puntuacion=puntuacion,
                    comentario=comentario,
                )

        # Actualizar el rating promedio del paquete o producto
        if detalle.paquete_id:
            self._update_package_rating(detalle.paquete_id)
        if detalle.producto_id:
            self._update_product_rating(detalle.producto_id)

        return Response({'mensaje': 'Calificación guardada correctamente.'})

    def _update_package_rating(self, paquete_id):
        try:
            avg_rating = (
                ExperienciaCalificacion.objects.filter(
                    detalle_venta__paquete=paquete_id,
                    detalle_venta__venta__estado_pago='Pagado',
                )
                .exclude(detalle_venta__estado__in=ESTADOS_CALIFICACION_EXCLUIDOS)
                .aggregate(Avg('puntuacion'))['puntuacion__avg']
                or 0
            )
            PaqueteTuristico.objects.filter(id=paquete_id).update(rating=avg_rating)
        except Exception:
            logger.exception("Error actualizando rating de paquete %s", paquete_id)

    def _update_product_rating(self, producto_id):
        try:
            avg_rating = (
                ExperienciaCalificacion.objects.filter(
                    detalle_venta__producto=producto_id,
                    detalle_venta__venta__estado_pago='Pagado',
                )
                .exclude(detalle_venta__estado__in=ESTADOS_CALIFICACION_EXCLUIDOS)
                .aggregate(Avg('puntuacion'))['puntuacion__avg']
                or 0
            )
            Productos.objects.filter(id=producto_id).update(rating=avg_rating)
        except Exception:
            logger.exception("Error actualizando rating de producto %s", producto_id)


class MisExperienciasTuristaView(APIView):
    """Vista para que el turista vea todos sus tours realizados y pendientes de calificar"""
    permission_classes = [IsTurista]

    def get(self, request):
        from .models import ReservaFecha
        user = request.user
        hoy = fecha_de_hoy()  # día de Colombia, no el UTC del servidor
        
        # 1. Automatización: Marcar como 'Realizado' si la fecha ya pasó
        pendientes = Detalles_Venta.objects.filter(
            venta__usuario=user,
            venta__estado_pago='Pagado',
            paquete__isnull=False,
            estado='Confirmado'
        )
        for det_up in pendientes:
            res_up = ReservaFecha.objects.filter(venta=det_up.venta, paquete_id=det_up.paquete_id).first()
            if res_up and res_up.fecha < hoy:
                det_up.estado = 'Realizado'
                det_up.save()

        # 2. Obtener solo detalles que ya han sido 'Realizados'
        detalles = Detalles_Venta.objects.filter(
            venta__usuario=user,
            venta__estado_pago='Pagado',
            paquete__isnull=False,
            estado__in=['Confirmado', 'Realizado']
        ).select_related('venta', 'paquete', 'paquete__agencia').order_by('-venta__fecha')
        
        resultado = []
        for det in detalles:
            try:
                paquete_obj = det.paquete
                if not paquete_obj:
                    continue
                    
                reserva = ReservaFecha.objects.filter(venta=det.venta, paquete_id=det.paquete_id).first()
                fecha_val = reserva.fecha if reserva else timezone.localdate(det.venta.fecha)
                
                evidencias = det.evidencias.all()
                calificacion = det.calificacion.first()
                
                # Acceso robusto a la información de la agencia
                agencia_info = {'id': None, 'nombre': "Agencia Local"}
                if paquete_obj.agencia:
                    agencia_info['id'] = paquete_obj.agencia.id
                    agencia_info['nombre'] = paquete_obj.agencia.nombre_agencia or paquete_obj.agencia.username

                resultado.append({
                    'id': det.id,
                    'tour_id': paquete_obj.id,
                    'tour_nombre': paquete_obj.nombre,
                    'agencia': agencia_info,
                    'fecha': fecha_val.strftime("%d de %B de %Y") if hasattr(fecha_val, 'strftime') else str(fecha_val),
                    'fecha_raw': str(fecha_val),
                    'personas': det.cantidad,
                    'estado': det.estado,
                    'evidencias': ExperienciaEvidenciaSerializer(evidencias, many=True).data,
                    'calificacion': ExperienciaCalificacionSerializer(calificacion).data if calificacion else None
                })
            except Exception:
                logger.exception("Error procesando detalle %s en MisExperienciasTuristaView", det.id)
                continue
            
        return Response(resultado)


class DescargarEvidenciasZipView(APIView):
    """Genera un archivo ZIP acotado en disco/RAM con todas las fotos de un tour"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        detalle = get_object_or_404(Detalles_Venta.objects.select_related('venta'), pk=pk)
        if detalle.venta.usuario_id != request.user.pk and not (
            detalle.paquete_id and PaqueteTuristico.objects.filter(pk=detalle.paquete_id, agencia_id=request.user.pk).exists()
        ):
            raise PermissionDenied('No puede descargar estas evidencias.')
        if detalle.venta.estado_pago != 'Pagado':
            raise ValidationError({'error': 'La compra no tiene pago confirmado.'})

        evidencias = list(detalle.evidencias.order_by('id')[:MAX_EVIDENCIAS_ZIP])
        if not evidencias:
            return Response(
                {'error': 'No hay imágenes disponibles para descargar.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        tmp = tempfile.SpooledTemporaryFile(max_size=5 * 1024 * 1024, mode='w+b')
        total_zip_bytes = 0
        errors = []

        try:
            session = requests.Session()
            session.headers.update({'User-Agent': 'AmazoniaViva-ZIP/1.0'})

            with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED) as zip_file:
                zip_file.writestr(
                    "leeme.txt",
                    f"Paquete de fotos para el tour #{pk}\nGenerado el: {timezone.localdate()}\n",
                )

                for i, ev in enumerate(evidencias):
                    img_url = getattr(ev.imagen, 'url', '') if ev.imagen else ''
                    if not _url_evidencia_permitida(img_url):
                        errors.append(f"Imagen {ev.id}: origen no permitido")
                        continue

                    try:
                        with session.get(
                            img_url,
                            timeout=(5, 20),
                            stream=True,
                            allow_redirects=False,
                        ) as img_resp:
                            if img_resp.status_code != 200:
                                errors.append(f"Imagen {ev.id}: error HTTP {img_resp.status_code}")
                                continue

                            content_length = img_resp.headers.get('Content-Length')
                            if content_length and content_length.isdigit() and int(content_length) > MAX_EVIDENCIA_IMAGE_BYTES:
                                errors.append(f"Imagen {ev.id}: supera el tamaño máximo permitido")
                                continue

                            img_buf = tempfile.SpooledTemporaryFile(max_size=2 * 1024 * 1024, mode='w+b')
                            try:
                                img_size = 0
                                excedida = False
                                for chunk in img_resp.iter_content(chunk_size=65536):
                                    if not chunk:
                                        continue
                                    img_size += len(chunk)
                                    if img_size > MAX_EVIDENCIA_IMAGE_BYTES or (total_zip_bytes + img_size) > MAX_ZIP_TOTAL_BYTES:
                                        excedida = True
                                        break
                                    img_buf.write(chunk)

                                if excedida:
                                    errors.append(f"Imagen {ev.id}: supera el límite de tamaño del paquete ZIP")
                                    continue
                                if img_size == 0:
                                    errors.append(f"Imagen {ev.id}: contenido vacío")
                                    continue

                                url_path = img_url.split('?')[0]
                                ext = url_path.rsplit('.', 1)[-1].lower() if '.' in url_path else 'jpg'
                                if ext not in ('jpg', 'jpeg', 'png', 'webp', 'gif'):
                                    ext = 'jpg'

                                filename = f"foto_{i + 1}.{ext}"
                                img_buf.seek(0)
                                with zip_file.open(filename, 'w') as zentry:
                                    while True:
                                        bloque = img_buf.read(65536)
                                        if not bloque:
                                            break
                                        zentry.write(bloque)
                                total_zip_bytes += img_size
                            finally:
                                img_buf.close()
                    except Exception:
                        logger.warning("Error descargando evidencia %s para ZIP %s", ev.id, pk)
                        errors.append(f"Imagen {ev.id}: error al descargar")
                        continue

                if errors:
                    zip_file.writestr("errores_log.txt", "\n".join(errors))
        except Exception:
            tmp.close()
            logger.exception("Error fatal al generar el ZIP para detalle %s", pk)
            return Response(
                {'error': 'Error interno al generar el archivo ZIP.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        tmp.seek(0)
        response = FileResponse(tmp, as_attachment=True, filename=f"experiencia_{pk}.zip", content_type='application/zip')
        return response

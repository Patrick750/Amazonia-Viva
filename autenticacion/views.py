from django.shortcuts import render, get_object_or_404
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from .schemas import CompraSerializer, CompraRespuestaSerializer
from rest_framework.response import Response
from rest_framework import status 
from rest_framework.permissions import IsAuthenticated, AllowAny
from .permissions import IsAgencia, IsProveedor, IsTurista, IsComprador, IsEmpresa
from .throttles import CredentialsThrottle, AuthEmailThrottle, RegistroThrottle, TokenRefreshThrottle
from .uploads import (
    MAX_BULK_COLS,
    MAX_BULK_FILE_BYTES,
    MAX_BULK_ROWS,
    MAX_CELL_CHARS,
    MAX_IMAGEN_PERFIL_BYTES,
    validar_archivo_imagen,
    validar_xlsx_zip_seguro,
)
from rest_framework.parsers import MultiPartParser
from .serializers import *
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from .models import *
import json
import calendar
import csv
import io
import xml.etree.ElementTree as ET
import zipfile
import openpyxl
from openpyxl.utils.exceptions import InvalidFileException
from django.http import HttpResponse, Http404
from rest_framework.exceptions import APIException, ValidationError
from django.conf import settings
from django.http import JsonResponse
from django.db.models import Count, Q, Sum, Avg, F
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from django.db import IntegrityError, transaction, models
from .serializers import calcular_cupos_disponibles
from .auth_emails import (
    enviar_correo_verificacion,
    enviar_correo_recuperacion,
    validar_token_verificacion,
)
import logging
import cloudinary.uploader
from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit

logger = logging.getLogger('autenticacion')

# Create your views here.


def _respuesta_registro(usuario, mensaje_base):
    if getattr(settings, 'EMAIL_VERIFICATION_REQUIRED', True):
        enviado = enviar_correo_verificacion(usuario, force=True)
        return Response(
            {
                "mensaje": f"{mensaje_base}. Revisa tu correo electrónico para verificar tu cuenta.",
                "exito": True,
                "requiere_verificacion": True,
                "email_enviado": enviado,
            },
            status=status.HTTP_201_CREATED,
        )

    usuario.email_verificado = True
    usuario.email_verificado_en = timezone.now()
    usuario.save(update_fields=['email_verificado', 'email_verificado_en'])
    return Response(
        {
            "mensaje": mensaje_base,
            "exito": True,
            "requiere_verificacion": False,
            "email_enviado": False,
        },
        status=status.HTTP_201_CREATED,
    )


#Registro de nueva agencia
class RegistroAgencia(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [RegistroThrottle]

    def post(self, request):
        serializers = AgenciaSerializer(data=request.data)
        if serializers.is_valid():
            usuario = serializers.save()
            return _respuesta_registro(usuario, "Agencia registrada exitosamente")
        return Response(serializers.errors, status=status.HTTP_400_BAD_REQUEST)

#registro de nuevo proveedor
class RegistroProveedor(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [RegistroThrottle]

    def post(self, request):
        selrializers = ProveedorSerializers(data=request.data)
        if selrializers.is_valid():
            usuario = selrializers.save()
            return _respuesta_registro(usuario, "Proveedor registrado exitosamente")
        return Response(selrializers.errors, status=status.HTTP_400_BAD_REQUEST)

#registro de nuevo turista
class RegistroTurista(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [RegistroThrottle]

    def post(self, request):
        serializers = TuristaSerializers(data=request.data)
        if serializers.is_valid():
            usuario = serializers.save()
            return _respuesta_registro(usuario, "Turista registrado exitosamente")
        return Response(serializers.errors, status=status.HTTP_400_BAD_REQUEST)

#verificacion de correo existente
class VerificarEmail(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [CredentialsThrottle]

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)

        formEmail = request.data.get('email')
        formUsername = request.data.get('username')
        formIdentidad = request.data.get('identidad')

        if formEmail:
            if not isinstance(formEmail, str):
                return Response({'error': 'Correo electrónico inválido.'}, status=status.HTTP_400_BAD_REQUEST)
            emailExiste = Usuario.objects.filter(email__iexact=formEmail.strip()).exists()
            return Response({
                'email': emailExiste
            })
        elif formUsername:
            if not isinstance(formUsername, str):
                return Response({'error': 'Nombre de usuario inválido.'}, status=status.HTTP_400_BAD_REQUEST)
            usernameExiste = Usuario.objects.filter(username=formUsername.strip()).exists()
            return Response({
                'username': usernameExiste
            })
        elif formIdentidad:
            if not isinstance(formIdentidad, str):
                return Response({'error': 'Número de identidad inválido.'}, status=status.HTTP_400_BAD_REQUEST)
            identidadExiste = Turista.objects.filter(numero_identidad=formIdentidad.strip()).exists()
            return Response({
                'identidad': identidadExiste
            })

        return Response(
            {'error': 'No se validaron los datos'}, status=status.HTTP_400_BAD_REQUEST
        )


class ConfirmarVerificacionEmailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthEmailThrottle]

    def post(self, request):
        serializer = VerificarEmailTokenSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        token = serializer.validated_data['token']
        try:
            payload = validar_token_verificacion(token)
        except signing.SignatureExpired:
            return Response(
                {
                    'error': 'El enlace de verificación ha expirado. Solicita uno nuevo.',
                    'code': 'token_expired',
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        except signing.BadSignature:
            return Response(
                {
                    'error': 'El enlace de verificación es inválido.',
                    'code': 'token_invalid',
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(payload, dict) or 'uid' not in payload or 'email' not in payload:
            return Response(
                {'error': 'El enlace de verificación es inválido.', 'code': 'token_invalid'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            user = Usuario.objects.select_for_update().filter(
                pk=payload['uid'],
                is_active=True,
            ).first()
            if user is None or user.email.strip().lower() != str(payload['email']).strip().lower():
                return Response(
                    {'error': 'El enlace de verificación es inválido.', 'code': 'token_invalid'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if user.email_verificado:
                return Response(
                    {
                        'error': 'Este correo electrónico ya fue verificado previamente.',
                        'code': 'already_verified',
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user.email_verificado = True
            user.email_verificado_en = timezone.now()
            user.save(update_fields=['email_verificado', 'email_verificado_en'])

        return Response(
            {
                'exito': True,
                'mensaje': 'Correo electrónico verificado exitosamente. Ya puedes iniciar sesión.',
            },
            status=status.HTTP_200_OK,
        )


class ReenviarVerificacionEmailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthEmailThrottle]

    def post(self, request):
        serializer = EmailSolicitudSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        user = Usuario.objects.filter(email__iexact=email, is_active=True).first()
        if user and not user.email_verificado:
            enviar_correo_verificacion(user, force=False)

        return Response(
            {
                'exito': True,
                'mensaje': 'Si el correo existe y está pendiente de verificación, recibirás un nuevo enlace.',
            },
            status=status.HTTP_200_OK,
        )


class SolicitarRecuperacionPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthEmailThrottle]

    def post(self, request):
        serializer = EmailSolicitudSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        user = Usuario.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            enviar_correo_recuperacion(user)

        return Response(
            {
                'exito': True,
                'mensaje': 'Si existe una cuenta asociada a ese correo, recibirás las instrucciones para restablecer tu contraseña.',
            },
            status=status.HTTP_200_OK,
        )


class ConfirmarRecuperacionPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthEmailThrottle]

    def post(self, request):
        serializer = ConfirmarResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uid = serializer.validated_data['uid']
        token = serializer.validated_data['token']
        new_password = serializer.validated_data['new_password']

        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = Usuario.objects.filter(pk=user_id, is_active=True).first()
        except (TypeError, ValueError, OverflowError):
            user = None

        if user is None or not default_token_generator.check_token(user, token):
            return Response(
                {
                    'error': 'El enlace de recuperación es inválido o ha expirado.',
                    'code': 'token_invalid',
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password, user)
        except DjangoValidationError as exc:
            return Response(
                {'new_password': list(exc.messages), 'error': ' '.join(exc.messages)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            user = Usuario.objects.select_for_update().get(pk=user.pk)
            if not default_token_generator.check_token(user, token):
                return Response(
                    {
                        'error': 'El enlace de recuperación es inválido o ha expirado.',
                        'code': 'token_invalid',
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user.set_password(new_password)
            update_fields = ['password']
            if not user.email_verificado:
                user.email_verificado = True
                user.email_verificado_en = timezone.now()
                update_fields.extend(['email_verificado', 'email_verificado_en'])
            user.save(update_fields=update_fields)

            for ot in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(token=ot)

        return Response(
            {
                'exito': True,
                'mensaje': 'Contraseña restablecida exitosamente.',
            },
            status=status.HTTP_200_OK,
        )


class Login(TokenObtainPairView):
    throttle_classes = [CredentialsThrottle]
    serializer_class = SerializersLogin


class RefreshTokenView(TokenRefreshView):
    throttle_classes = [TokenRefreshThrottle]


class Logout(APIView):
    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            refresh_token = request.data.get('refresh_token')
            token = RefreshToken(refresh_token)
            if str(token['user_id']) != str(request.user.pk):
                return Response({'error': 'Token ajeno.'}, status=403)
            token.blacklist()
            logger.info('Logout exitoso')
            return Response({'mensaje': 'Sesion cerrada exitosamente'}, status=status.HTTP_205_RESET_CONTENT)
        except (Http404, APIException):
            raise
        except Exception:
            return Response({'mensaje': 'Token de renovación inválido.'}, status=status.HTTP_400_BAD_REQUEST)

class Actividades(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        try:
            actividades = Actividad.objects.all()
            serializer = SerializersActividades(actividades, many=True)
            return Response(serializer.data)
        except (Http404, APIException):
            raise
        except Exception:
            logger.exception('No se pudo consultar el catálogo de actividades')
            return Response(
                {'mensaje': 'No se pudo consultar el catálogo de actividades.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class EstandarPaquetesView(APIView):
    """Expone la versión y las fuentes que usa la ficha técnica de MEJ-003."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        from .estandar_turistico import construir_resumen_estandar

        resumen = construir_resumen_estandar()
        resumen['actividades_reguladas'] = SerializersActividades(
            Actividad.objects.filter(es_turismo_aventura=True).order_by('nombre'),
            many=True,
        ).data
        return Response(resumen)

class NewPack(APIView):
    permission_classes = [IsAgencia]
    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        nombre = request.data.get('nombre')
        nombre_val = nombre if isinstance(nombre, str) else (str(nombre) if isinstance(nombre, (int, float)) and not isinstance(nombre, bool) else None)
        if nombre_val and PaqueteTuristico.objects.filter(agencia_id=request.user.pk, nombre__iexact=nombre_val).exists():
            return Response({"nombre": ["Ya tienes un paquete con este nombre."]}, status=status.HTTP_400_BAD_REQUEST)
            
        serializer = SerializersCreateNewPack(data=request.data)
        if serializer.is_valid():
            try:
                # Obtener el objeto Agencia del usuario autenticado
                agencia = Agencia.objects.get(pk=request.user.pk)
                serializer.save(agencia=agencia)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except Agencia.DoesNotExist:
                return Response(
                    {"error": "Solo las agencias pueden crear paquetes turísticos."},
                    status=status.HTTP_403_FORBIDDEN
                )
            except (Http404, APIException):
                raise
            except Exception as e:
                return Response({"error": 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:   
            logger.warning('Datos de paquete inválidos')
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class UpdatePack(APIView):
    permission_classes = [IsAgencia]
    def put(self, request, pk):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            paquete = PaqueteTuristico.objects.get(pk=pk, agencia_id=request.user.pk)
        except PaqueteTuristico.DoesNotExist:
            return Response({"error": "Paquete no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        nombre = request.data.get('nombre')
        nombre_val = nombre if isinstance(nombre, str) else (str(nombre) if isinstance(nombre, (int, float)) and not isinstance(nombre, bool) else None)
        # Solo se exige un nombre único cuando se cambia: hay paquetes anteriores con nombres repetidos
        # y no deben quedar imposibles de editar por ello.
        cambia_nombre = bool(nombre_val) and nombre_val.strip().lower() != paquete.nombre.strip().lower()
        if cambia_nombre and PaqueteTuristico.objects.filter(agencia_id=request.user.pk, nombre__iexact=nombre_val).exclude(pk=pk).exists():
            return Response({"nombre": ["Ya tienes un paquete con este nombre."]}, status=status.HTTP_400_BAD_REQUEST)

        serializer = SerializersCreateNewPack(paquete, data=request.data, partial=True)
        if serializer.is_valid():
            try:
                serializer.save(agencia=paquete.agencia)
                return Response(serializer.data, status=status.HTTP_200_OK)
            except (Http404, APIException):
                raise
            except Exception as e:
                return Response({"error": 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:   
            logger.warning('Datos de paquete inválidos')
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class DeletePack(APIView):
    permission_classes = [IsAgencia]
    def delete(self, request, pk):
        try:
            paquete = PaqueteTuristico.objects.get(pk=pk, agencia_id=request.user.pk)
            paquete.activo = False
            paquete.save(update_fields=['activo'])
            return Response({"mensaje": "Paquete eliminado exitosamente"}, status=status.HTTP_200_OK)
        except PaqueteTuristico.DoesNotExist:
            return Response({"error": "Paquete no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({"error": 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PaquetesTuristicos(APIView):
    permission_classes = [IsAgencia]

    def get(self, request):
        try:
            agencia_id = request.user.pk
            
            if agencia_id:
                filtro_agencia = agencia_id
            elif hasattr(request.user, 'agencia'):
                filtro_agencia = request.user.agencia.id
            else:
                return Response([])

            # EXACTAMENTE 1 ÚNICA CONSULTA SQL
            # Se utiliza raw SQL o values()/list dict para unir imágenes y categorías en 1 solo viaje a la DB
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        p.id, p.activo, p.nombre, p.descripcion, p.precio, 
                        p.duracion, p.capacidad, p.ubicacion, p.latitud, p.longitud, p.itinerario,
                        p.incluido, p.rating, p.agencia_id, p.categoria_paquete_id,
                        p.fecha_realizacion, p.tipo_paquete,
                        p.modalidades_turismo, p.clasificacion_actividades,
                        p.requisitos_participantes, p.condiciones_operacion,
                        p.medidas_seguridad, p.informacion_sostenibilidad,
                        p.certificacion_aventura,
                        c.nombre AS categoria_nombre,
                        (SELECT COALESCE(SUM(dv.cantidad), 0) 
                         FROM autenticacion_detalles_venta dv 
                         JOIN autenticacion_venta v ON v.id = dv.venta_id
                         WHERE dv.paquete = p.id AND v.estado_pago = 'Pagado'
                           AND dv.estado NOT IN ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado')) AS reservas_totales,
                        (SELECT COALESCE(SUM(rf.cantidad), 0) 
                         FROM autenticacion_reservafecha rf 
                         JOIN autenticacion_venta v ON v.id = rf.venta_id 
                         WHERE rf.paquete_id = p.id AND v.estado IN ('Completado', 'Pendiente')
                           AND v.id NOT IN (
                               SELECT dv2.venta_id 
                               FROM autenticacion_detalles_venta dv2 
                               WHERE dv2.paquete = p.id AND dv2.estado IN ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado')
                           )
                        ) AS reservas_completadas
                    FROM autenticacion_paqueteturistico p
                    LEFT JOIN autenticacion_categoriapaquete c ON c.id = p.categoria_paquete_id
                    WHERE p.agencia_id = %s
                """, [filtro_agencia])
                
                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()

            # Obtener IDs para traer imágenes en la misma consulta o procesar struct
            # Traer imágenes mediante subquery agrupado en JSON si Postgres o formatear
            # Para garantizar 1 sola consulta SQL estricta:
            # Traemos las imágenes mediante subquery GROUP_CONCAT / JSON_GROUP_ARRAY si aplica o lista básica
            paquetes_list = []
            for row in rows:
                item = dict(zip(columns, row))
                for campo_json, valor_predeterminado in (
                    ('itinerario', []), ('incluido', []),
                    ('modalidades_turismo', []), ('clasificacion_actividades', []),
                    ('certificacion_aventura', {}),
                ):
                    if isinstance(item.get(campo_json), str):
                        try:
                            item[campo_json] = json.loads(item[campo_json])
                        except (TypeError, ValueError):
                            item[campo_json] = valor_predeterminado
                capacidad = item['capacidad'] or 0
                reservas_comp = item['reservas_completadas'] or 0
                
                if item['tipo_paquete'] == 'fijo' and item['fecha_realizacion']:
                    item['cupos_disponibles'] = max(0, capacidad - reservas_comp)
                else:
                    item['cupos_disponibles'] = capacidad

                item['actividades'] = []
                item['categoria_paquete'] = item['categoria_paquete_id']
                item['agencia'] = item['agencia_id']
                paquetes_list.append(item)

            # Cargar imágenes asociadas en 1 consulta secundaria o unir imágenes mediante Raw
            if paquetes_list:
                p_ids = [p['id'] for p in paquetes_list]
                from .models import DestinoTuristico
                imagenes = DestinoTuristico.objects.filter(paquete_id__in=p_ids)
                img_map = {}
                for img in imagenes:
                    if img.paquete_id not in img_map:
                        img_map[img.paquete_id] = []
                    img_map[img.paquete_id].append({
                        'id': img.id,
                        'url': img.imagen.url if img.imagen else None,
                        'es_portada': img.es_portada,
                    })
                for p in paquetes_list:
                    p['imagen_paquete'] = img_map.get(p['id'], [])

                actividades_por_paquete = {}
                relaciones = PaqueteTuristico.actividades.through.objects.filter(
                    paqueteturistico_id__in=p_ids
                ).values_list('paqueteturistico_id', 'actividad_id')
                for paquete_id, actividad_id in relaciones:
                    actividades_por_paquete.setdefault(paquete_id, []).append(actividad_id)
                for p in paquetes_list:
                    p['actividades'] = actividades_por_paquete.get(p['id'], [])

            return Response(paquetes_list)
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'mensaje': 'Hubo un error al obtener los paquetes', 'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CargaMasivaPaquetesAPIView(APIView):
    permission_classes = [IsAgencia]

    def get(self, request):
        wb = openpyxl.Workbook()
        try:
            ws = wb.active
            ws.title = "Plantilla Tours"

            headers = [
                "nombre", "descripcion", "precio", "duracion", "capacidad",
                "tipo_paquete", "ubicacion", "categoria_id",
                "modalidades_turismo", "fecha_realizacion",
                "requisitos_participantes", "condiciones_operacion",
                "medidas_seguridad", "informacion_sostenibilidad",
            ]
            ws.append(headers)

            ejemplo = [
                "Expedición Selva", "Un viaje increíble por el Amazonas", 150000, "3 días", 10,
                "flexible", "Leticia", 1,
                "naturaleza", "",
                "Ropa cómoda y repelente", "Operación sujeta a clima fluvial",
                "Chaleco salvavidas y botiquín", "Respeto por comunidades locales",
            ]
            ws.append(ejemplo)

            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except Exception:
                        pass
                ws.column_dimensions[column].width = max_length + 2

            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename="plantilla_tours.xlsx"'
            wb.save(response)
            return response
        finally:
            wb.close()

    def post(self, request):
        try:
            if not hasattr(request.user, 'agencia'):
                return Response({"error": "No tienes una cuenta de agencia activa."}, status=status.HTTP_403_FORBIDDEN)

            agencia = request.user.agencia
            archivo = request.FILES.get('archivo')
            if not archivo:
                return Response({"error": "No se ha proporcionado ningún archivo."}, status=status.HTTP_400_BAD_REQUEST)
            if not getattr(archivo, 'size', 0) or archivo.size <= 0:
                return Response({"error": "El archivo está vacío."}, status=status.HTTP_400_BAD_REQUEST)
            if archivo.size > MAX_BULK_FILE_BYTES:
                return Response(
                    {"error": f"El archivo no puede superar los {MAX_BULK_FILE_BYTES // (1024 * 1024)} MB."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            nombre_archivo = (archivo.name or '').lower()
            paquetes_a_crear = []
            paquetes_a_actualizar = []
            errores = []
            nombres_en_lote = set()
            modalidades_permitidas = set(
                ModalidadTurismo.objects.filter(
                    activa=True,
                    estandar__activo=True,
                ).values_list('codigo', flat=True)
            )
            campos_base = {
                'nombre', 'descripcion', 'precio', 'duracion', 'capacidad',
                'tipo_paquete', 'ubicacion', 'categoria_id',
                'modalidades_turismo', 'fecha_realizacion',
                'requisitos_participantes', 'condiciones_operacion',
                'medidas_seguridad', 'informacion_sostenibilidad',
                'cert_organismo', 'cert_codigo', 'cert_vigente_hasta',
            }

            def _parse_fecha_celda(raw_val):
                if isinstance(raw_val, datetime):
                    return raw_val.date()
                if isinstance(raw_val, date):
                    return raw_val
                if raw_val is None:
                    return None
                cleaned = str(raw_val).strip()
                if not cleaned:
                    return None
                return date.fromisoformat(cleaned)

            def procesar_fila(fila, numero_fila):
                try:
                    cleaned_fila = {}
                    raw_fecha_val = None
                    raw_cert_vig_val = None
                    for k, v in fila.items():
                        if k:
                            key_clean = str(k).strip().lower()
                            if key_clean == 'fecha_realizacion':
                                raw_fecha_val = v
                            elif key_clean == 'cert_vigente_hasta':
                                raw_cert_vig_val = v
                            val_clean = str(v).strip() if v is not None else ""
                            if val_clean.lower() == 'none':
                                val_clean = ""
                            if len(val_clean) > MAX_CELL_CHARS:
                                errores.append(f"Fila {numero_fila}: La columna '{key_clean}' supera {MAX_CELL_CHARS} caracteres.")
                                return
                            cleaned_fila[key_clean] = val_clean

                    nombre = cleaned_fila.get('nombre', '')
                    descripcion = cleaned_fila.get('descripcion', '')
                    precio_str = cleaned_fila.get('precio', '')
                    duracion = cleaned_fila.get('duracion', '')
                    capacidad_str = cleaned_fila.get('capacidad', '1')
                    tipo_paquete = cleaned_fila.get('tipo_paquete', 'flexible').lower() or 'flexible'
                    ubicacion = cleaned_fila.get('ubicacion', '')
                    categoria_id_str = cleaned_fila.get('categoria_id', '')
                    modalidades_raw = cleaned_fila.get('modalidades_turismo', '')
                    requisitos = cleaned_fila.get('requisitos_participantes', '')
                    condiciones = cleaned_fila.get('condiciones_operacion', '')
                    seguridad = cleaned_fila.get('medidas_seguridad', '')
                    sostenibilidad = cleaned_fila.get('informacion_sostenibilidad', '')
                    cert_org = cleaned_fila.get('cert_organismo', '')
                    cert_cod = cleaned_fila.get('cert_codigo', '')

                    if not nombre or len(nombre) > 200:
                        errores.append(f"Fila {numero_fila}: El nombre es obligatorio y debe tener máximo 200 caracteres.")
                        return
                    if not descripcion:
                        errores.append(f"Fila {numero_fila}: La descripción es obligatoria.")
                        return
                    if not duracion or len(duracion) > 100:
                        errores.append(f"Fila {numero_fila}: La duración es obligatoria y debe tener máximo 100 caracteres.")
                        return
                    if not ubicacion or len(ubicacion) > 255:
                        errores.append(f"Fila {numero_fila}: La ubicación es obligatoria y debe tener máximo 255 caracteres.")
                        return

                    if nombre.lower() in nombres_en_lote:
                        errores.append(f"Fila {numero_fila}: El paquete '{nombre}' está repetido en el archivo. Se ignoró.")
                        return
                    nombres_en_lote.add(nombre.lower())

                    try:
                        if not precio_str:
                            raise ValueError
                        precio = Decimal(precio_str)
                        if not precio.is_finite() or precio < Decimal('0.01') or precio > Decimal('99999999.99'):
                            raise ValueError
                        precio = precio.quantize(Decimal('0.01'))
                    except (InvalidOperation, ValueError):
                        errores.append(f"Fila {numero_fila}: El precio debe ser un número válido mayor a 0.")
                        return

                    try:
                        cap_dec = Decimal(capacidad_str) if capacidad_str else Decimal('1')
                        if (
                            not cap_dec.is_finite()
                            or cap_dec != cap_dec.to_integral_value()
                            or cap_dec < 1
                            or cap_dec > 2147483647
                        ):
                            raise ValueError
                        capacidad = int(cap_dec)
                    except (InvalidOperation, ValueError):
                        errores.append(f"Fila {numero_fila}: Los cupos deben ser un entero mayor o igual a 1.")
                        return

                    if tipo_paquete not in ['fijo', 'flexible']:
                        errores.append(f"Fila {numero_fila}: tipo_paquete debe ser 'fijo' o 'flexible'.")
                        return

                    fecha_realizacion = None
                    if tipo_paquete == 'fijo':
                        try:
                            fecha_realizacion = _parse_fecha_celda(raw_fecha_val)
                        except (ValueError, TypeError):
                            fecha_realizacion = None
                        if fecha_realizacion is None:
                            errores.append(f"Fila {numero_fila}: Un paquete 'fijo' requiere fecha_realizacion válida (YYYY-MM-DD).")
                            return
                        activo_val = fecha_realizacion >= timezone.localdate()
                    else:
                        activo_val = True

                    modalidades = []
                    if modalidades_raw:
                        partes = [p.strip().lower() for p in modalidades_raw.replace(';', ',').split(',') if p.strip()]
                        modalidades = list(dict.fromkeys(partes))
                        invalidas = [m for m in modalidades if m not in modalidades_permitidas]
                        if invalidas:
                            errores.append(f"Fila {numero_fila}: Modalidades no reconocidas: {', '.join(invalidas)}.")
                            return

                    incluido = []
                    for key, value in cleaned_fila.items():
                        if key not in campos_base and value:
                            incluido.append({"item": f"{key.capitalize()}: {value}"})

                    categoria = None
                    if categoria_id_str:
                        try:
                            cat_dec = Decimal(categoria_id_str)
                            if not cat_dec.is_finite() or cat_dec != cat_dec.to_integral_value() or cat_dec <= 0:
                                raise ValueError
                            cat_id = int(cat_dec)
                            if cat_id > 2147483647:
                                raise ValueError
                            categoria = CategoriaPaquete.objects.filter(id=cat_id).first()
                        except (InvalidOperation, ValueError):
                            categoria = None
                        if not categoria:
                            errores.append(f"Fila {numero_fila}: Categoría '{categoria_id_str}' no encontrada o inválida.")
                            return
                    else:
                        categoria = CategoriaPaquete.objects.order_by('id').first()

                    paquete_existente = PaqueteTuristico.objects.filter(agencia=agencia, nombre__iexact=nombre).first()

                    if not paquete_existente and not modalidades:
                        errores.append(f"Fila {numero_fila}: Debe especificar al menos una modalidad válida en modalidades_turismo.")
                        return

                    modalidades_efectivas = modalidades if modalidades else (paquete_existente.modalidades_turismo if paquete_existente else [])
                    certificacion_aventura = paquete_existente.certificacion_aventura if paquete_existente else {}
                    if 'aventura' in modalidades_efectivas:
                        req_ef = requisitos or (paquete_existente.requisitos_participantes if paquete_existente else '')
                        cond_ef = condiciones or (paquete_existente.condiciones_operacion if paquete_existente else '')
                        seg_ef = seguridad or (paquete_existente.medidas_seguridad if paquete_existente else '')
                        if not (str(req_ef).strip() and str(cond_ef).strip() and str(seg_ef).strip()):
                            errores.append(f"Fila {numero_fila}: Un paquete de aventura requiere requisitos_participantes, condiciones_operacion y medidas_seguridad.")
                            return
                        try:
                            vigencia_cert = _parse_fecha_celda(raw_cert_vig_val)
                        except (ValueError, TypeError):
                            vigencia_cert = None
                        if cert_org and cert_cod and vigencia_cert and vigencia_cert >= timezone.localdate():
                            certificacion_aventura = {
                                'estado': 'vigente',
                                'organismo': cert_org,
                                'codigo': cert_cod,
                                'vigente_hasta': vigencia_cert.isoformat(),
                            }
                        else:
                            errores.append(f"Fila {numero_fila}: Un paquete de aventura requiere cert_organismo, cert_codigo y cert_vigente_hasta vigente.")
                            return

                    if paquete_existente:
                        nuevas_modalidades = modalidades if modalidades else paquete_existente.modalidades_turismo
                        son_iguales = (
                            paquete_existente.descripcion == descripcion
                            and Decimal(str(paquete_existente.precio)) == precio
                            and paquete_existente.duracion == duracion
                            and paquete_existente.capacidad == capacidad
                            and paquete_existente.tipo_paquete == tipo_paquete
                            and paquete_existente.fecha_realizacion == fecha_realizacion
                            and paquete_existente.ubicacion == ubicacion
                            and paquete_existente.categoria_paquete_id == (categoria.id if categoria else None)
                            and paquete_existente.incluido == incluido
                            and paquete_existente.modalidades_turismo == nuevas_modalidades
                            and paquete_existente.requisitos_participantes == requisitos
                            and paquete_existente.condiciones_operacion == condiciones
                            and paquete_existente.medidas_seguridad == seguridad
                            and paquete_existente.informacion_sostenibilidad == sostenibilidad
                            and paquete_existente.certificacion_aventura == certificacion_aventura
                            and paquete_existente.activo == activo_val
                        )
                        if son_iguales:
                            errores.append(f"Fila {numero_fila}: El paquete '{nombre}' no tiene cambios. Se omitió.")
                            return
                        paquete_existente.descripcion = descripcion
                        paquete_existente.precio = precio
                        paquete_existente.duracion = duracion
                        paquete_existente.capacidad = capacidad
                        paquete_existente.tipo_paquete = tipo_paquete
                        paquete_existente.fecha_realizacion = fecha_realizacion
                        paquete_existente.ubicacion = ubicacion
                        paquete_existente.categoria_paquete = categoria
                        paquete_existente.incluido = incluido
                        paquete_existente.modalidades_turismo = nuevas_modalidades
                        paquete_existente.requisitos_participantes = requisitos
                        paquete_existente.condiciones_operacion = condiciones
                        paquete_existente.medidas_seguridad = seguridad
                        paquete_existente.informacion_sostenibilidad = sostenibilidad
                        paquete_existente.certificacion_aventura = certificacion_aventura
                        paquete_existente.activo = activo_val
                        paquetes_a_actualizar.append(paquete_existente)
                    else:
                        paquetes_a_crear.append(PaqueteTuristico(
                            nombre=nombre,
                            descripcion=descripcion,
                            precio=precio,
                            duracion=duracion,
                            capacidad=capacidad,
                            tipo_paquete=tipo_paquete,
                            fecha_realizacion=fecha_realizacion,
                            ubicacion=ubicacion,
                            agencia=agencia,
                            categoria_paquete=categoria,
                            incluido=incluido,
                            itinerario=[],
                            modalidades_turismo=modalidades,
                            requisitos_participantes=requisitos,
                            condiciones_operacion=condiciones,
                            medidas_seguridad=seguridad,
                            informacion_sostenibilidad=sostenibilidad,
                            certificacion_aventura=certificacion_aventura,
                            activo=activo_val,
                        ))
                except (Http404, APIException):
                    raise
                except Exception:
                    errores.append(f"Fila {numero_fila}: Error inesperado al validar la fila.")

            if nombre_archivo.endswith('.csv'):
                archivo.seek(0)
                raw = archivo.read(MAX_BULK_FILE_BYTES + 1)
                if len(raw) > MAX_BULK_FILE_BYTES:
                    return Response(
                        {"error": f"El archivo no puede superar los {MAX_BULK_FILE_BYTES // (1024 * 1024)} MB."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if b'\x00' in raw:
                    return Response({"error": "El archivo CSV contiene bytes inválidos."}, status=status.HTTP_400_BAD_REQUEST)
                try:
                    decoded_file = raw.decode('utf-8-sig')
                except UnicodeDecodeError:
                    return Response({"error": "El archivo CSV debe estar codificado en UTF-8."}, status=status.HTTP_400_BAD_REQUEST)

                reader = csv.DictReader(io.StringIO(decoded_file), delimiter=',')
                if not reader.fieldnames:
                    return Response({"error": "El archivo CSV está vacío."}, status=status.HTTP_400_BAD_REQUEST)
                if len(reader.fieldnames) > MAX_BULK_COLS:
                    return Response(
                        {"error": f"El archivo supera el máximo de {MAX_BULK_COLS} columnas permitidas."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                filas_procesadas = 0
                for i, row in enumerate(reader, start=2):
                    if not any(str(v).strip() for v in row.values() if v is not None):
                        continue
                    filas_procesadas += 1
                    if filas_procesadas > MAX_BULK_ROWS:
                        return Response(
                            {"error": f"El archivo supera el máximo de {MAX_BULK_ROWS} filas por carga."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
                    procesar_fila(row, i)

            elif nombre_archivo.endswith('.xlsx'):
                validar_xlsx_zip_seguro(archivo)
                try:
                    wb = openpyxl.load_workbook(archivo, read_only=True, data_only=True)
                    try:
                        ws = wb.active
                        if ws is None:
                            return Response({"error": "El archivo Excel no contiene hojas válidas."}, status=status.HTTP_400_BAD_REQUEST)
                        rows_iter = ws.iter_rows(values_only=True)
                        header_row = next(rows_iter, None)
                        if not header_row or not any(h is not None and str(h).strip() for h in header_row):
                            return Response({"error": "El archivo Excel está vacío."}, status=status.HTTP_400_BAD_REQUEST)
                        if len(header_row) > MAX_BULK_COLS:
                            return Response(
                                {"error": f"El archivo supera el máximo de {MAX_BULK_COLS} columnas permitidas."},
                                status=status.HTTP_400_BAD_REQUEST,
                            )

                        headers = [str(h).strip() if h is not None and str(h).strip() else f"col_{idx}" for idx, h in enumerate(header_row)]
                        filas_procesadas = 0
                        for i, row in enumerate(rows_iter, start=2):
                            if not any(str(v).strip() for v in row if v is not None):
                                continue
                            filas_procesadas += 1
                            if filas_procesadas > MAX_BULK_ROWS:
                                return Response(
                                    {"error": f"El archivo supera el máximo de {MAX_BULK_ROWS} filas por carga."},
                                    status=status.HTTP_400_BAD_REQUEST,
                                )
                            row_dict = dict(zip(headers, row))
                            procesar_fila(row_dict, i)
                    finally:
                        wb.close()
                except (Http404, APIException):
                    raise
                except (InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError):
                    return Response(
                        {"error": "El archivo Excel está corrupto o no tiene un formato válido."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            else:
                return Response({"error": "Formato de archivo no soportado. Use .csv o .xlsx"}, status=status.HTTP_400_BAD_REQUEST)

            with transaction.atomic():
                if paquetes_a_crear:
                    PaqueteTuristico.objects.bulk_create(paquetes_a_crear)
                if paquetes_a_actualizar:
                    PaqueteTuristico.objects.bulk_update(paquetes_a_actualizar, fields=[
                        'descripcion', 'precio', 'duracion', 'capacidad',
                        'tipo_paquete', 'fecha_realizacion', 'ubicacion',
                        'categoria_paquete', 'incluido', 'modalidades_turismo',
                        'requisitos_participantes', 'condiciones_operacion',
                        'medidas_seguridad', 'informacion_sostenibilidad',
                        'certificacion_aventura', 'activo',
                    ])

            return Response({
                "mensaje": f"Se crearon {len(paquetes_a_crear)} y se actualizaron {len(paquetes_a_actualizar)} tours exitosamente.",
                "errores": errores,
                "creados": len(paquetes_a_crear)
            }, status=status.HTTP_200_OK)

        except (Http404, APIException):
            raise
        except Exception:
            return Response({'error': 'Error al procesar el archivo.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CatalogoTours(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        try:
            from django.utils import timezone as tz
            from django.db import connection

            agencia_id = request.query_params.get('agencia_id', None)
            tipo = request.query_params.get('tipo', None)  # 'fijo' | 'flexible'

            # Auto-expirar paquetes fijos pasados en 1 consulta masiva si aplica
            PaqueteTuristico.objects.filter(
                activo=True,
                tipo_paquete='fijo',
                fecha_realizacion__lt=tz.localdate()
            ).update(activo=False)

            where_clauses = ["p.activo IS TRUE"]
            params = []
            if agencia_id:
                where_clauses.append("p.agencia_id = %s")
                params.append(agencia_id)
            if tipo in ('fijo', 'flexible'):
                where_clauses.append("p.tipo_paquete = %s")
                params.append(tipo)

            where_str = " AND ".join(where_clauses)

            # Configuración de Paginación administrada desde settings.py
            from django.conf import settings
            page_size = getattr(settings, 'CATALOGO_PAGE_SIZE', 20)

            try:
                page = max(1, int(request.query_params.get('page', 1)))
            except (ValueError, TypeError):
                page = 1

            try:
                page_size = max(1, int(request.query_params.get('page_size', page_size)))
            except (ValueError, TypeError):
                pass

            offset = (page - 1) * page_size

            # Obtener conteo total
            with connection.cursor() as cursor:
                cursor.execute(f"SELECT COUNT(*) FROM autenticacion_paqueteturistico p WHERE {where_str}", params)
                total_count = cursor.fetchone()[0]

            query_params_sql = params + [page_size, offset]

            with connection.cursor() as cursor:
                cursor.execute(f"""
                    SELECT 
                        p.id, p.nombre, p.descripcion, p.precio, p.duracion,
                        p.ubicacion, p.ubicacion AS ciudad, p.rating, p.activo,
                        p.fecha_realizacion, p.tipo_paquete, p.capacidad,
                        p.agencia_id, a.nombre_agencia,
                        COALESCE(a.documentos_verificados_admin, FALSE) AS proveedor_validado,
                        (CASE WHEN (COALESCE(TRIM(a.nit), '') <> '' OR COALESCE(TRIM(a.rut), '') <> '' OR COALESCE(TRIM(a.rnt), '') <> '') THEN TRUE ELSE FALSE END) AS documentacion_registrada,
                        p.categoria_paquete_id, c.nombre AS categoria_paquete_nombre,
                        (SELECT COALESCE(SUM(dv.cantidad), 0) FROM autenticacion_detalles_venta dv JOIN autenticacion_venta v ON v.id = dv.venta_id WHERE dv.paquete = p.id AND v.estado_pago = 'Pagado' AND dv.estado NOT IN ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado')) AS reservas_totales,
                        (SELECT COUNT(ec.id) FROM autenticacion_experienciacalificacion ec JOIN autenticacion_detalles_venta dv ON dv.id = ec.detalle_venta_id JOIN autenticacion_venta v ON v.id = dv.venta_id WHERE dv.paquete = p.id AND v.estado_pago = 'Pagado') AS num_calificaciones,
                        (SELECT COALESCE(MAX(act.nivel_riesgo), 0) FROM autenticacion_actividad act JOIN autenticacion_paqueteturistico_actividades pa ON pa.actividad_id = act.id WHERE pa.paqueteturistico_id = p.id) AS nivel_riesgo,
                        (SELECT COALESCE(SUM(rf.cantidad), 0) 
                         FROM autenticacion_reservafecha rf 
                         JOIN autenticacion_venta v ON v.id = rf.venta_id 
                         WHERE rf.paquete_id = p.id AND v.estado IN ('Completado', 'Pendiente')
                           AND v.id NOT IN (
                               SELECT dv2.venta_id FROM autenticacion_detalles_venta dv2 WHERE dv2.paquete = p.id AND dv2.estado IN ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado')
                           )
                        ) AS reservas_completadas
                    FROM autenticacion_paqueteturistico p
                    LEFT JOIN autenticacion_agencia a ON a.usuario_ptr_id = p.agencia_id
                    LEFT JOIN autenticacion_categoriapaquete c ON c.id = p.categoria_paquete_id
                    WHERE {where_str}
                    ORDER BY p.id DESC
                    LIMIT %s OFFSET %s
                """, query_params_sql)

                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()

            resultado = []
            p_ids = []
            for row in rows:
                item = dict(zip(columns, row))
                item['proveedor_validado'] = bool(item.get('proveedor_validado'))
                item['documentacion_registrada'] = bool(item.get('documentacion_registrada'))
                cap = item['capacidad'] or 0
                res_comp = item['reservas_completadas'] or 0
                if item['tipo_paquete'] == 'fijo' and item['fecha_realizacion']:
                    item['cupos_disponibles'] = max(0, cap - res_comp)
                else:
                    item['cupos_disponibles'] = cap
                item.pop('reservas_completadas', None)
                item.pop('capacidad', None)
                item['imagen_portada'] = None
                resultado.append(item)
                p_ids.append(item['id'])

            if p_ids:
                from .models import DestinoTuristico
                imagenes = DestinoTuristico.objects.filter(paquete_id__in=p_ids)
                img_map = {}
                for img in imagenes:
                    if img.paquete_id not in img_map or img.es_portada:
                        img_map[img.paquete_id] = img.imagen.url if img.imagen else None
                for res in resultado:
                    res['imagen_portada'] = img_map.get(res['id'], None)

            import math
            return Response({
                'count': total_count,
                'page': page,
                'page_size': page_size,
                'total_pages': math.ceil(total_count / page_size) if page_size > 0 else 1,
                'results': resultado
            })
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CuposDisponiblesView(APIView):
    """GET /api/cupos/<pk>/?fecha=YYYY-MM-DD
    Devuelve cupos disponibles para un paquete en una fecha específica."""
    authentication_classes = []
    permission_classes = []

    def get(self, request, pk):
        try:
            from django.utils import timezone as tz
            from datetime import date as date_type
            from .serializers import calcular_cupos_disponibles
            paquete = get_object_or_404(PaqueteTuristico, pk=pk)
            fecha_str = request.query_params.get('fecha', None)

            fecha = None
            if fecha_str:
                try:
                    from datetime import date
                    fecha = date.fromisoformat(fecha_str)
                except ValueError:
                    return Response({'error': 'Formato de fecha inválido. Use YYYY-MM-DD.'}, status=status.HTTP_400_BAD_REQUEST)
            
            cupos = calcular_cupos_disponibles(paquete, fecha)
            return Response({
                'paquete_id': pk,
                'capacidad': paquete.capacidad,
                'cupos_disponibles': cupos,
                'fecha': fecha_str or (str(paquete.fecha_realizacion) if paquete.fecha_realizacion else None),
                'tipo_paquete': paquete.tipo_paquete,
            })
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CategoriaPaqueteListView(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        try:
            categorias = CategoriaPaquete.objects.all()
            serializer = CategoriaPaqueteSerializer(categorias, many=True)
            return Response(serializer.data)
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CategoriaProductoListView(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        try:
            categorias = Categorias.objects.all()
            serializer = CategoriaProductoSerializer(categorias, many=True)
            return Response(serializer.data)
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CatalogoProductos(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        try:
            from django.db import connection

            tipo = request.query_params.get('tipo', None)
            proveedor_id = request.query_params.get('proveedor_id', None)

            where_clauses = ["p.disponible = TRUE"]
            params = []
            if tipo:
                where_clauses.append("p.tipo_catalogo = %s")
                params.append(tipo)
            if proveedor_id:
                where_clauses.append("p.proveedor_id = %s")
                params.append(proveedor_id)

            where_str = " AND ".join(where_clauses)

            with connection.cursor() as cursor:
                cursor.execute(f"""
                    SELECT 
                        p.id, p.nombre, p.precio, p.stock, p.disponible, p.tipo_catalogo, p.rating, p.caracteristicas,
                        p.proveedor_id, pr.nombre_empresa AS nombre_proveedor,
                        COALESCE(pr.documentos_verificados_admin, FALSE) AS proveedor_validado,
                        (CASE WHEN (COALESCE(TRIM(pr.nit), '') <> '' OR COALESCE(TRIM(pr.rut), '') <> '') THEN TRUE ELSE FALSE END) AS documentacion_registrada,
                        c.nombre AS nombre_categoria,
                        (SELECT COALESCE(SUM(dv.cantidad), 0) FROM autenticacion_detalles_venta dv JOIN autenticacion_venta v ON v.id = dv.venta_id WHERE dv.producto = p.id AND v.estado_pago = 'Pagado' AND dv.estado NOT IN ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto')) AS ventas_totales,
                        (SELECT COUNT(ec.id) FROM autenticacion_experienciacalificacion ec JOIN autenticacion_detalles_venta dv ON dv.id = ec.detalle_venta_id JOIN autenticacion_venta v ON v.id = dv.venta_id WHERE dv.producto = p.id AND v.estado_pago = 'Pagado') AS num_calificaciones
                    FROM autenticacion_productos p
                    LEFT JOIN autenticacion_proveedor pr ON pr.usuario_ptr_id = p.proveedor_id
                    LEFT JOIN autenticacion_categorias c ON c.id = p.categorias_id
                    WHERE {where_str}
                """, params)

                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()

            resultado = []
            prod_ids = []
            for row in rows:
                item = dict(zip(columns, row))
                item['proveedor_validado'] = bool(item.get('proveedor_validado'))
                item['documentacion_registrada'] = bool(item.get('documentacion_registrada'))
                caract = item.get('caracteristicas')
                
                # Formatear descripcion_corta, marca y modelo directamente
                if isinstance(caract, dict):
                    sub = [f"{k}: {v}" for k, v in list(caract.items())[:3]]
                    item['descripcion_corta'] = ' · '.join(sub) if sub else 'Sin descripción'
                    item['marca'] = ''
                    item['modelo'] = ''
                elif isinstance(caract, list):
                    item['descripcion_corta'] = 'Sin descripción'
                    item['marca'] = next((x.get('valor', '') for x in caract if isinstance(x, dict) and x.get('clave') == 'Marca'), '')
                    item['modelo'] = next((x.get('valor', '') for x in caract if isinstance(x, dict) and x.get('clave') == 'Modelo'), '')
                else:
                    item['descripcion_corta'] = 'Sin descripción'
                    item['marca'] = ''
                    item['modelo'] = ''

                item.pop('caracteristicas', None)
                item['imagen_portada'] = None
                resultado.append(item)
                prod_ids.append(item['id'])

            if prod_ids:
                from .models import ProductoImagen
                imagenes = ProductoImagen.objects.filter(producto_id__in=prod_ids)
                img_map = {}
                for img in imagenes:
                    if img.producto_id not in img_map or img.es_portada:
                        img_map[img.producto_id] = img.imagen.url if img.imagen else None
                for res in resultado:
                    res['imagen_portada'] = img_map.get(res['id'], None)

            return Response(resultado)
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class FavoritoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            favoritos = Favoritos.objects.filter(usuario=request.user).select_related(
                'producto', 'producto__categorias',
                'paquetes', 'paquetes__categoria_paquete'
            ).prefetch_related('producto__imagen_producto', 'paquetes__imagen_paquete')
            serializer = FavoritoDetailSerializer(favoritos, many=True)
            return Response(serializer.data)
        except (Http404, APIException):
            raise
        except Exception as e:
            logger.error('Error interno de operación')
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            if not isinstance(request.data, dict):
                return Response(
                    {'error': 'Formato de solicitud inválido.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            raw_producto = request.data.get('producto')
            raw_paquetes = request.data.get('paquetes')

            has_prod = raw_producto not in (None, '')
            has_paq = raw_paquetes not in (None, '')
            if has_prod == has_paq:
                return Response(
                    {'error': 'Debe proporcionar exactamente un producto o un paquete.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            def _parse_pos_int(val):
                if isinstance(val, bool):
                    return None
                if isinstance(val, int):
                    return val if 1 <= val <= 2147483647 else None
                if isinstance(val, str):
                    cleaned = val.strip()
                    if cleaned.isascii() and cleaned.isdigit():
                        parsed = int(cleaned)
                        return parsed if 1 <= parsed <= 2147483647 else None
                return None

            producto_id = _parse_pos_int(raw_producto) if has_prod else None
            paquetes_id = _parse_pos_int(raw_paquetes) if has_paq else None
            if (has_prod and producto_id is None) or (has_paq and paquetes_id is None):
                return Response(
                    {'error': 'Identificador inválido.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if producto_id is not None and not Productos.objects.filter(pk=producto_id).exists():
                return Response({'error': 'Producto no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
            if paquetes_id is not None and not PaqueteTuristico.objects.filter(pk=paquetes_id).exists():
                return Response({'error': 'Paquete no encontrado.'}, status=status.HTTP_404_NOT_FOUND)

            filtros = {
                'usuario': request.user,
                'producto_id': producto_id,
                'paquetes_id': paquetes_id,
            }
            favorito = Favoritos.objects.filter(**filtros).first()

            created = False
            if not favorito:
                try:
                    with transaction.atomic():
                        favorito = Favoritos.objects.create(**filtros)
                    created = True
                except IntegrityError:
                    favorito = Favoritos.objects.filter(**filtros).first()
                    if not favorito:
                        return Response(
                            {'error': 'No se pudo registrar el favorito.'},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

            serializer = FavoritoSerializer(favorito)
            return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
        except (Http404, APIException):
            raise
        except Exception as e:
            logger.error('Error interno de operación')
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, pk):
        favorito = get_object_or_404(Favoritos, pk=pk, usuario=request.user)
        favorito.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class CarritoView(APIView):
    permission_classes = [IsComprador]

    def get(self, request):
        try:
            carrito, _ = Carrito.objects.get_or_create(usuario=request.user, status=True)
            items = Items.objects.filter(carrito=carrito).select_related(
                'producto', 'producto__categorias',
                'paquetes'
            ).prefetch_related('producto__imagen_producto', 'paquetes__imagen_paquete')
            
            serializer = CarritoItemDetailSerializer(items, many=True)
            return Response(serializer.data)
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        from .compras import entero_positivo, fecha_item
        from .serializers import calcular_cupos_disponibles
        from rest_framework.exceptions import ValidationError
        if not isinstance(request.data, dict):
            raise ValidationError({'error': 'Formato de solicitud inválido.'})
        producto_id, paquete_id = request.data.get('producto'), request.data.get('paquetes')
        if bool(producto_id) == bool(paquete_id):
            raise ValidationError({'error': 'Seleccione exactamente un producto o paquete.'})
        ident = entero_positivo(producto_id or paquete_id, 2147483647)
        cantidad = entero_positivo(request.data.get('cantidad', 1))
        fecha = None
        if producto_id:
            obj = get_object_or_404(Productos, pk=ident, disponible=True,
                tipo_catalogo='agencias' if hasattr(request.user, 'agencia') else 'turistas')
            if cantidad > obj.stock:
                raise ValidationError({'error': 'Stock insuficiente.'})
        else:
            if not hasattr(request.user, 'turista'):
                return Response({'error': 'Solo turistas pueden reservar paquetes.'}, status=403)
            obj = get_object_or_404(PaqueteTuristico, pk=ident, activo=True)
            if obj.tipo_paquete == 'fijo' and obj.fecha_realizacion and obj.fecha_realizacion < timezone.localdate():
                obj.activo = False
                obj.save(update_fields=['activo'])
                raise Http404
            raw_fecha = request.data.get('fecha_reserva')
            if obj.tipo_paquete == 'flexible' and (raw_fecha is None or str(raw_fecha).strip() == ''):
                fecha = None
                if cantidad > obj.capacidad:
                    raise ValidationError({'error': 'Cupos insuficientes.'})
            else:
                fecha = fecha_item(obj, raw_fecha)
                if calcular_cupos_disponibles(obj, fecha) < cantidad:
                    raise ValidationError({'error': 'Cupos insuficientes.'})
        carrito, _ = Carrito.objects.get_or_create(usuario=request.user, status=True)
        item, created = Items.objects.update_or_create(carrito=carrito,
            producto_id=ident if producto_id else None, paquetes_id=ident if paquete_id else None,
            defaults={'cantidad': cantidad, 'precio': obj.precio, 'fecha_reserva': fecha})
        return Response(CarritoItemSerializer(item).data, status=201 if created else 200)

    def patch(self, request, pk=None):
        from .compras import entero_positivo, fecha_item
        from .serializers import calcular_cupos_disponibles
        from rest_framework.exceptions import ValidationError
        if not isinstance(request.data, dict):
            raise ValidationError({'error': 'Formato de solicitud inválido.'})
        item = get_object_or_404(Items, pk=pk, carrito__usuario=request.user)
        if 'cantidad' in request.data:
            item.cantidad = entero_positivo(request.data['cantidad'])
        if item.producto_id:
            if not item.producto.disponible or item.cantidad > item.producto.stock:
                raise ValidationError({'error': 'Stock insuficiente.'})
        if 'fecha_reserva' in request.data and item.paquetes_id:
            raw_fecha = request.data['fecha_reserva']
            if item.paquetes.tipo_paquete == 'flexible' and (raw_fecha is None or str(raw_fecha).strip() == ''):
                item.fecha_reserva = None
            else:
                item.fecha_reserva = fecha_item(item.paquetes, raw_fecha)
        if item.paquetes_id:
            if not item.paquetes.activo or (
                item.paquetes.tipo_paquete == 'fijo'
                and item.paquetes.fecha_realizacion
                and item.paquetes.fecha_realizacion < timezone.localdate()
            ):
                raise ValidationError({'error': 'Paquete no disponible.'})
            fecha_ref = item.fecha_reserva or (
                item.paquetes.fecha_realizacion if item.paquetes.tipo_paquete == 'fijo' else None
            )
            if calcular_cupos_disponibles(item.paquetes, fecha_ref) < item.cantidad:
                raise ValidationError({'error': 'Cupos insuficientes.'})
        item.precio = item.producto.precio if item.producto_id else item.paquetes.precio
        item.save()
        return Response(CarritoItemSerializer(item).data)

    def delete(self, request, pk=None):
        try:
            if pk:
                # Eliminar un item específico
                item = get_object_or_404(Items, pk=pk, carrito__usuario=request.user)
                item.delete()
                return Response(status=status.HTTP_204_NO_CONTENT)
            else:
                # Vaciar el carrito completo (opcional, pero útil)
                carrito = Carrito.objects.filter(usuario=request.user, status=True).first()
                if carrito:
                    Items.objects.filter(carrito=carrito).delete()
                return Response(status=status.HTTP_204_NO_CONTENT)
        except (Http404, APIException):
            raise
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DetalleTourPublico(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, pk):
        tour = get_object_or_404(PaqueteTuristico, pk=pk, activo=True)
        if tour.tipo_paquete == 'fijo' and tour.fecha_realizacion and tour.fecha_realizacion < timezone.localdate():
            tour.activo = False
            tour.save(update_fields=['activo'])
            raise Http404
        serializer = SerializerDetalleTour(tour)
        return Response(serializer.data)

class DetalleProductoPublico(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, pk):
        producto = get_object_or_404(Productos, pk=pk, disponible=True)
        serializer = SerializerDetalleProducto(producto)
        return Response(serializer.data)

class UserStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        fav_count = Favoritos.objects.filter(usuario=request.user).count()
        
        # Obtener el carrito activo
        carrito = Carrito.objects.filter(usuario=request.user, status=True).first()
        if not carrito:
            return Response({'favorites_count': fav_count, 'cart_count': 0})

        # Contar paquetes únicos y productos únicos
        paquetes_unicos = Items.objects.filter(carrito=carrito, paquetes__isnull=False).values('paquetes').distinct().count()
        productos_unicos = Items.objects.filter(carrito=carrito, producto__isnull=False).values('producto').distinct().count()
        
        return Response({
            'favorites_count': fav_count,
            'cart_count': paquetes_unicos + productos_unicos
        })

class DashboardKPIsView(APIView):
    permission_classes = [IsEmpresa]

    def get(self, request):
        user = request.user
        now = timezone.localtime()

        def _parse_query_int(param_name, default_val, min_val, max_val):
            raw = request.query_params.get(param_name)
            if raw is None or str(raw).strip() == '':
                return default_val
            cleaned = str(raw).strip()
            if not (cleaned.isascii() and cleaned.isdigit()):
                raise ValidationError({param_name: f'El parámetro {param_name} debe ser un entero válido.'})
            val = int(cleaned)
            if not (min_val <= val <= max_val):
                raise ValidationError({param_name: f'El parámetro {param_name} debe estar entre {min_val} y {max_val}.'})
            return val

        months_range = _parse_query_int('months', 24, 1, 60)
        month = _parse_query_int('month', now.month, 1, 12)
        year = _parse_query_int('year', now.year, 2000, 2100)

        if hasattr(user, 'agencia'):
            return self._get_agencia_kpis(user, months_range, month, year)
        elif hasattr(user, 'proveedor'):
            return self._get_proveedor_kpis(user, months_range, month, year)
        else:
            return Response({'error': 'Rol no soportado para este dashboard.'}, status=status.HTTP_403_FORBIDDEN)

    def _get_agencia_kpis(self, user, range_months=24, month=None, year=None):
        from .models import PaqueteTuristico, Detalles_Venta, ExperienciaCalificacion

        bogota_tz = timezone.get_current_timezone()
        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        paquetes_ids = PaqueteTuristico.objects.filter(agencia_id=user.id).values_list('id', flat=True)
        detalles_base = Detalles_Venta.objects.filter(paquete__in=paquetes_ids, venta__estado_pago='Pagado')
        estados_excluidos = ['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado']
        
        # Filtrar detalles por el mes seleccionado para los KPIs
        detalles_mes = detalles_base.filter(venta__fecha__date__range=[start_date, end_date])
        
        # 1. Ingresos del Mes
        ingresos_total = detalles_mes.exclude(estado__in=estados_excluidos).aggregate(
            total=Sum(models.F('precio_unitario') * models.F('cantidad'), output_field=models.DecimalField())
        )['total'] or Decimal('0.00')
        
        # 2. Tours Vendidos en el Mes
        tours_vendidos = detalles_mes.exclude(estado__in=estados_excluidos).aggregate(
            total=Sum('cantidad')
        )['total'] or 0
        
        # 3. Satisfacción Promedio del Mes
        satisfaccion = ExperienciaCalificacion.objects.filter(
            detalle_venta__paquete__in=paquetes_ids,
            detalle_venta__venta__estado_pago='Pagado',
            detalle_venta__venta__fecha__date__range=[start_date, end_date]
        ).aggregate(avg=Avg('puntuacion'))['avg'] or 0
        
        # 4. Reservas Pendientes del Mes
        pendientes = detalles_mes.filter(estado='Confirmado').count()
        
        # 5. Datos para el gráfico diario (Días del mes seleccionado)
        ventas_historico = detalles_base.filter(
            venta__fecha__date__range=[start_date, end_date]
        ).exclude(estado__in=estados_excluidos).annotate(
            dia=TruncDate('venta__fecha', tzinfo=bogota_tz)
        ).values('dia').annotate(
            total=Sum(models.F('precio_unitario') * models.F('cantidad'), output_field=models.DecimalField())
        ).order_by('dia')

        # Formatear datos para el gráfico
        labels = []
        series = []
        stats_dict = { v['dia']: float(v['total']) for v in ventas_historico }
        
        # Iterar todos los días del mes seleccionado
        current_day = start_date
        # Solo mostrar hasta el día actual si es el mes actual, sino todo el mes
        today_date = timezone.localdate()
        limit_date = end_date if end_date < today_date else today_date
        
        while current_day <= limit_date:
            labels.append(current_day.strftime('%d %b'))
            series.append(stats_dict.get(current_day, 0.0))
            current_day += timedelta(days=1)


        # 6. Datos para el gráfico de barras (Rango variable relativo al mes seleccionado)
        # Calculamos la fecha de inicio del rango (X meses atrás desde el mes seleccionado)
        rel_year = year
        rel_month = month - (range_months - 1)
        while rel_month <= 0:
            rel_month += 12
            rel_year -= 1
        
        start_dt_range = timezone.make_aware(datetime(rel_year, rel_month, 1, 0, 0, 0), bogota_tz)
        ventas_mensuales = detalles_base.exclude(estado__in=estados_excluidos).filter(
            venta__fecha__gte=start_dt_range
        ).annotate(
            mes_trunc=TruncMonth('venta__fecha', tzinfo=bogota_tz)
        ).values('mes_trunc').annotate(
            total=Sum(models.F('precio_unitario') * models.F('cantidad'), output_field=models.DecimalField())
        ).order_by('mes_trunc')

        monthly_labels = []
        monthly_series = []
        stats_monthly_dict = { v['mes_trunc'].strftime('%Y-%m'): float(v['total']) for v in ventas_mensuales }
        
        for i in range(range_months - 1, -1, -1):
            y = year
            m = month - i
            while m <= 0:
                m += 12
                y -= 1
            
            key = f"{y}-{m:02d}"
            d_obj = date(y, m, 1)
            monthly_labels.append(d_obj.strftime('%b %Y'))
            monthly_series.append(stats_monthly_dict.get(key, 0.0))

        return Response({
            'kpis': [
                {
                    'title': "Ingresos Totales", 
                    'value': f"${ingresos_total:,.0f}".replace(',', '.'),
                    'trend': "Basado en ventas confirmadas", 
                    'trendType': "up"
                },
                {
                    'title': "Tours Vendidos", 
                    'value': f"{tours_vendidos}",
                    'trend': "Total pasajeros transportados", 
                    'trendType': "up"
                },
                {
                    'title': "Satisfacción Promedio", 
                    'value': f"{satisfaccion:.1f} ★",
                    'trend': f"Basado en {ExperienciaCalificacion.objects.filter(detalle_venta__paquete__in=paquetes_ids, detalle_venta__venta__estado_pago='Pagado').count()} reseñas", 
                    'trendType': "neutral"
                },
                {
                    'title': "Reservas Pendientes", 
                    'value': f"{pendientes}",
                    'trend': "Requieren atención logística", 
                    'trendType': "down" if pendientes > 0 else "neutral"
                }
            ],
            'chart_data': {
                'labels': labels,
                'series': [
                    {
                        'name': 'Ingresos por Venta',
                        'data': series
                    }
                ]
            },
            'monthly_chart_data': {
                'labels': monthly_labels,
                'series': [
                    {
                        'name': 'Ganancias Mensuales',
                        'data': monthly_series
                    }
                ]
            }
        })

    def _get_proveedor_kpis(self, user, range_months=24, month=None, year=None):
        from .models import Productos, Detalles_Venta, ExperienciaCalificacion

        bogota_tz = timezone.get_current_timezone()
        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        productos_qs = Productos.objects.filter(proveedor_id=user.id)
        productos_ids = productos_qs.values_list('id', flat=True)
        detalles_base = Detalles_Venta.objects.filter(producto__in=productos_ids, venta__estado_pago='Pagado')
        estados_excluidos = ['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto']
        
        # Filtrar detalles por el mes seleccionado
        detalles_mes = detalles_base.filter(venta__fecha__date__range=[start_date, end_date])
        
        # 1. Total Productos Vendidos en el Mes
        vendidos_cont = detalles_mes.exclude(estado__in=estados_excluidos).aggregate(
            total=Sum('cantidad')
        )['total'] or 0
        
        # 2. Ingresos del Mes
        ingresos_total = detalles_mes.exclude(estado__in=estados_excluidos).aggregate(
            total=Sum(models.F('precio_unitario') * models.F('cantidad'), output_field=models.DecimalField())
        )['total'] or Decimal('0.00')
        
        # 3. Productos Activos (Este es absoluto, pero podríamos filtrarlo si fuera necesario)
        activos = productos_qs.filter(disponible=True).count()
        
        # 4. Pedidos Pendientes del Mes
        pendientes = detalles_mes.filter(estado='Pendiente de Empaque').count()
        
        # 5. Calificación Promedio del Mes
        satisfaccion = ExperienciaCalificacion.objects.filter(
            detalle_venta__producto__in=productos_ids,
            detalle_venta__venta__estado_pago='Pagado',
            detalle_venta__venta__fecha__date__range=[start_date, end_date]
        ).aggregate(avg=Avg('puntuacion'))['avg'] or 0
        
        # 6. Total Clientes del Mes
        clientes = detalles_mes.exclude(estado__in=estados_excluidos).values('venta_id').distinct().count()
        
        # 7. Datos para el gráfico diario (Días del mes seleccionado)
        ventas_historico = detalles_base.filter(
            venta__fecha__date__range=[start_date, end_date]
        ).exclude(estado__in=estados_excluidos).annotate(
            dia=TruncDate('venta__fecha', tzinfo=bogota_tz)
        ).values('dia').annotate(
            total=Sum(models.F('precio_unitario') * models.F('cantidad'), output_field=models.DecimalField())
        ).order_by('dia')

        # Formatear datos para el gráfico
        labels = []
        series = []
        stats_dict = { v['dia']: float(v['total']) for v in ventas_historico }
        
        # Iterar todos los días del mes
        current_day = start_date
        today_date = timezone.localdate()
        limit_date = end_date if end_date < today_date else today_date
        
        while current_day <= limit_date:
            labels.append(current_day.strftime('%d %b'))
            series.append(stats_dict.get(current_day, 0.0))
            current_day += timedelta(days=1)


        # 8. Datos para el gráfico de barras (Rango variable relativo al mes seleccionado)
        rel_year = year
        rel_month = month - (range_months - 1)
        while rel_month <= 0:
            rel_month += 12
            rel_year -= 1
        
        start_dt_range = timezone.make_aware(datetime(rel_year, rel_month, 1, 0, 0, 0), bogota_tz)
        ventas_mensuales = detalles_base.exclude(estado__in=estados_excluidos).filter(
            venta__fecha__gte=start_dt_range
        ).annotate(
            mes_trunc=TruncMonth('venta__fecha', tzinfo=bogota_tz)
        ).values('mes_trunc').annotate(
            total=Sum(models.F('precio_unitario') * models.F('cantidad'), output_field=models.DecimalField())
        ).order_by('mes_trunc')

        monthly_labels = []
        monthly_series = []
        stats_monthly_dict = { v['mes_trunc'].strftime('%Y-%m'): float(v['total']) for v in ventas_mensuales }
        
        for i in range(range_months - 1, -1, -1):
            y = year
            m = month - i
            while m <= 0:
                m += 12
                y -= 1
            
            key = f"{y}-{m:02d}"
            d_obj = date(y, m, 1)
            monthly_labels.append(d_obj.strftime('%b %Y'))
            monthly_series.append(stats_monthly_dict.get(key, 0.0))

        return Response({
            'kpis': [
                {
                    'title': "Total Productos Vendidos", 
                    'value': f"{vendidos_cont}",
                    'trend': "Unidades despachadas", 
                    'trendType': "neutral"
                },
                {
                    'title': "Ingresos Totales", 
                    'value': f"${ingresos_total:,.0f}".replace(',', '.'),
                    'trend': "Ventas globales netas", 
                    'trendType': "neutral"
                },
                {
                    'title': "Productos Activos", 
                    'value': f"{activos}",
                    'trend': "En el catálogo actual", 
                    'trendType': "neutral"
                },
                {
                    'title': "Pedidos Pendientes", 
                    'value': f"{pendientes}",
                    'trend': "Por procesar y enviar", 
                    'trendType': "neutral"
                },
                {
                    'title': "Calificación Promedio", 
                    'value': f"{satisfaccion:.1f} ★",
                    'trend': "Basado en todas las reseñas", 
                    'trendType': "neutral"
                },
                {
                    'title': "Total Clientes", 
                    'value': f"{clientes}",
                    'trend': "Clientes únicos atendidos", 
                    'trendType': "neutral"
                }
            ],
            'chart_data': {
                'labels': labels,
                'series': [
                    {
                        'name': 'Ingresos por Venta',
                        'data': series
                    }
                ]
            },
            'monthly_chart_data': {
                'labels': monthly_labels,
                'series': [
                    {
                        'name': 'Ganancias Mensuales',
                        'data': monthly_series
                    }
                ]
            }
        })


class PerfilPublicoView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, id):
        tipo = request.query_params.get('tipo')
        
        if tipo == 'agencia' or not tipo:
            try:
                agencia = Agencia.objects.get(pk=id)
                serializer = AgenciaPerfilSerializer(agencia)
                data = serializer.data
                data['es_agencia'] = True
                return Response(data)
            except Agencia.DoesNotExist:
                if tipo == 'agencia':
                    return Response({'error': 'Agencia no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        if tipo == 'proveedor' or not tipo:
            try:
                proveedor = Proveedor.objects.get(pk=id)
                serializer = ProveedorPerfilSerializer(proveedor)
                data = serializer.data
                data['es_proveedor'] = True
                return Response(data)
            except Proveedor.DoesNotExist:
                pass
                
        return Response({'error': 'Perfil público no encontrado.'}, status=status.HTTP_404_NOT_FOUND)


class PerfilView(APIView):
    """
    GET  /api/perfil/  → Devuelve el perfil del usuario autenticado según su rol.
    PATCH /api/perfil/ → Actualiza parcialmente el perfil. Ignora campos bloqueados.
    """
    permission_classes = [IsAuthenticated]

    def _get_instance_and_serializer(self, user):
        """
        Detecta el rol del usuario y retorna (instancia, clase_serializer).
        SEGURIDAD: Se utiliza 'user.pk' para garantizar que un usuario solo acceda a su propio perfil.
        """
        try:
            agencia = Agencia.objects.get(pk=user.pk)
            return agencia, AgenciaPerfilSerializer
        except Agencia.DoesNotExist:
            pass

        try:
            proveedor = Proveedor.objects.get(pk=user.pk)
            return proveedor, ProveedorPerfilSerializer
        except Proveedor.DoesNotExist:
            pass

        try:
            turista = Turista.objects.get(pk=user.pk)
            return turista, TuristaPerfilSerializer
        except Turista.DoesNotExist:
            pass

        return None, None

    def get(self, request):
        instance, SerializerClass = self._get_instance_and_serializer(request.user)
        if instance is None:
            return Response(
                {'error': 'No se encontró un perfil asociado a este usuario.'},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = SerializerClass(instance)
        return Response(serializer.data)

    def patch(self, request):
        instance, SerializerClass = self._get_instance_and_serializer(request.user)
        if instance is None:
            return Response(
                {'error': 'No se encontró un perfil asociado a este usuario.'},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = SerializerClass(instance, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


IMAGEN_PERFIL_MAX_BYTES = 20 * 1024 * 1024
IMAGEN_PERFIL_FORMATOS = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}


def _borrar_imagen_remota(recurso):
    """Libera la imagen anterior en Cloudinary. Si falla, la foto del perfil ya cambió: solo se avisa en el registro."""
    public_id = getattr(recurso, 'public_id', None)
    if not public_id:
        return
    try:
        cloudinary.uploader.destroy(public_id, invalidate=True)
    except Exception:
        logger.warning('No se pudo borrar una imagen anterior de Cloudinary.')


class PerfilFotoView(APIView):
    """
    Foto de perfil (logotipo en las agencias) y portada de la cuenta de quien tiene la sesión abierta.
    - POST   /api/perfil/foto/?tipo=perfil|portada → agrega o reemplaza la imagen.
    - DELETE /api/perfil/foto/?tipo=perfil|portada → la elimina.
    Solo se modifica la cuenta autenticada; el servidor valida el formato y el tamaño.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    @staticmethod
    def _cuenta(usuario):
        for relacion in ('agencia', 'proveedor', 'turista'):
            if hasattr(usuario, relacion):
                return getattr(usuario, relacion)
        return None

    @staticmethod
    def _campo(cuenta, tipo):
        if tipo == 'portada':
            return 'foto_portada' if hasattr(cuenta, 'foto_portada') else None
        if hasattr(cuenta, 'logotipo'):  # Agencia
            return 'logotipo'
        return 'foto_perfil' if hasattr(cuenta, 'foto_perfil') else None  # Proveedor / Turista

    def _preparar(self, request):
        """Devuelve (cuenta, campo, error): la cuenta y el campo a modificar, o la respuesta de error."""
        tipo = request.query_params.get('tipo', 'perfil')
        if tipo not in ('perfil', 'portada'):
            return None, None, Response({'error': 'El tipo debe ser «perfil» o «portada».'}, status=status.HTTP_400_BAD_REQUEST)
        cuenta = self._cuenta(request.user)
        if cuenta is None:
            return None, None, Response({'error': 'Perfil no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        campo = self._campo(cuenta, tipo)
        if campo is None:
            return None, None, Response({'error': 'Este tipo de perfil no admite esa imagen.'}, status=status.HTTP_400_BAD_REQUEST)
        return cuenta, campo, None

    def post(self, request):
        cuenta, campo, error = self._preparar(request)
        if error:
            return error
        archivo = request.FILES.get('foto') or request.FILES.get('portada')
        if not archivo:
            return Response({'error': 'No se proporcionó ningún archivo. Usa el campo "foto" o "portada".'}, status=status.HTTP_400_BAD_REQUEST)
        validar_archivo_imagen(archivo, max_bytes=MAX_IMAGEN_PERFIL_BYTES)

        anterior = getattr(cuenta, campo)
        try:
            setattr(cuenta, campo, archivo)
            cuenta.save(update_fields=[campo])
            cuenta.refresh_from_db()
        except Exception:
            logger.error('Error interno de operación')
            return Response({'error': 'Error interno al procesar la imagen.', 'detalle': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        _borrar_imagen_remota(anterior)
        return Response({'foto_url': getattr(cuenta, campo).url}, status=status.HTTP_200_OK)

    def delete(self, request):
        cuenta, campo, error = self._preparar(request)
        if error:
            return error
        anterior = getattr(cuenta, campo)
        if anterior:
            setattr(cuenta, campo, None)
            cuenta.save(update_fields=[campo])
            _borrar_imagen_remota(anterior)
        return Response({'foto_url': None}, status=status.HTTP_200_OK)

class ConfigLegalView(APIView):
    """Expone la información legal corporativa y la política unificada de cancelación."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            'razon_social': getattr(settings, 'CORPORATE_LEGAL_NAME', 'Amazonia Viva'),
            'nit': getattr(settings, 'CORPORATE_NIT', ''),
            'rnt': getattr(settings, 'CORPORATE_RNT', ''),
            'correo_soporte': getattr(settings, 'CORPORATE_SUPPORT_EMAIL', ''),
            'correo_privacidad': getattr(settings, 'CORPORATE_PRIVACY_EMAIL', ''),
            'telefono_soporte': getattr(settings, 'CORPORATE_SUPPORT_PHONE', ''),
            'ciudad': getattr(settings, 'CORPORATE_CITY', 'Leticia, Amazonas - Colombia'),
            'politica_cancelacion': {
                'tours': [
                    {'min_dias': 30, 'max_dias': None, 'porcentaje': 100, 'etiqueta': '30 o más días antes: Reembolso del 100%'},
                    {'min_dias': 15, 'max_dias': 29, 'porcentaje': 80, 'etiqueta': '15 a 29 días antes: Reembolso del 80%'},
                    {'min_dias': 7, 'max_dias': 14, 'porcentaje': 40, 'etiqueta': '7 a 14 días antes: Reembolso del 40%'},
                    {'min_dias': 0, 'max_dias': 6, 'porcentaje': 0, 'etiqueta': 'Menos de 7 días (0 a 6 días): Sin reembolso'},
                ],
                'productos': {
                    'cancelacion_gratuita_estado': 'Pendiente de Empaque',
                    'nota_en_ruta': 'Una vez enviado (Enviado, En Tránsito o Llegó), espera la entrega para solicitar devolución.',
                    'retracto_dias_habiles': 5,
                },
                'pedidos_pendientes_minutos': 30,
                'requiere_conciliacion': True,
            },
        })

class ConfirmarPasswordView(APIView):
    throttle_classes = [CredentialsThrottle]
    """
    Verifica la contraseña del usuario antes de desbloquear secciones sensibles.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({"error": "Formato de solicitud inválido."}, status=status.HTTP_400_BAD_REQUEST)

        password = request.data.get('password')

        if not isinstance(password, str) or not password:
            return Response(
                {"error": "La contraseña es obligatoria."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar contra el usuario actual
        if request.user.check_password(password):
            return Response({"success": True, "mensaje": "Acceso concedido."}, status=status.HTTP_200_OK)
        else:
            return Response({"error": "Contraseña incorrecta."}, status=status.HTTP_401_UNAUTHORIZED)

class ProcesarPagoView(APIView):
    permission_classes = [IsComprador]

    @extend_schema(request=CompraSerializer, responses={200: CompraRespuestaSerializer, 201: CompraRespuestaSerializer}, description='Crea un pedido pendiente o simulado. Los precios se calculan en el servidor. Una clave repetida con el mismo contenido devuelve la venta original.')
    def post(self, request):
        from .compras import procesar_compra
        from rest_framework.exceptions import ValidationError
        if settings.CHECKOUT_MODE == 'disabled':
            return Response({'error': 'Las compras están suspendidas hasta habilitar pagos verificables.'}, status=503)
        if settings.PAYMENT_PROVIDER == 'wompi' and settings.CHECKOUT_MODE == 'pending':
            from .wompi import verificar_configuracion
            verificar_configuracion()
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            venta, created = procesar_compra(request.user, request.data)
        except ValidationError:
            raise
        except Exception:
            logger.error('No se pudo procesar la compra')
            return Response({'error': 'Error interno al procesar la compra.'}, status=500)
        enlace = None
        if settings.PAYMENT_PROVIDER == 'wompi' and venta.ambiente_pago:
            from .wompi import checkout_url
            enlace = checkout_url(venta)
        return Response({'exito': True, 'checkout_url': enlace, 'venta_id': venta.pk, 'total': str(venta.total),
                         'moneda': venta.moneda, 'estado_pago': venta.estado_pago,
                         'mensaje': 'Demostración sin cobro real.' if venta.estado_pago == 'Simulado' else 'Pedido pendiente de confirmación de pago.'},
                        status=201 if created else 200)


class MisReservasView(APIView):
    permission_classes = [IsTurista]
    """
    GET /api/mis-reservas/
    Devuelve todas las reservas de paquetes turísticos del turista autenticado.
    Cada ítem incluye estado semántico: 'Confirmado', 'Cancelado' o 'Realizado'.
    """

    def get(self, request):
        from datetime import date as date_type
        try:
            if not Turista.objects.filter(pk=request.user.pk).exists():
                return Response({'error': 'Acceso restringido a turistas.'}, status=status.HTTP_403_FORBIDDEN)

            detalles = list(Detalles_Venta.objects.filter(
                venta__usuario=request.user,
                venta__estado_pago='Pagado',
                paquete__isnull=False,
            ).select_related('venta').order_by('-venta__fecha'))

            if not detalles:
                return Response([], status=status.HTTP_200_OK)

            paquete_ids = list(set(d.paquete_id for d in detalles if d.paquete_id))
            venta_ids = list(set(d.venta_id for d in detalles if d.venta_id))
            detalle_ids = [d.id for d in detalles]

            # 1. Traer paquetes batch
            paquetes_map = {}
            if paquete_ids:
                paquetes_map = {
                    p.id: p for p in PaqueteTuristico.objects.filter(pk__in=paquete_ids).select_related('agencia').prefetch_related('imagen_paquete')
                }

            # 2. Traer reservas fecha batch
            reservas_fecha_map = {}
            if paquete_ids and venta_ids:
                reservas_fecha_map = {
                    (rf.paquete_id, rf.venta_id): str(rf.fecha)
                    for rf in ReservaFecha.objects.filter(paquete_id__in=paquete_ids, venta_id__in=venta_ids)
                }

            # 3. Traer calificaciones batch
            calificaciones_map = {}
            if detalle_ids:
                califs = ExperienciaCalificacion.objects.filter(detalle_venta_id__in=detalle_ids)
                for c in califs:
                    calificaciones_map[c.detalle_venta_id] = {
                        'id': c.id,
                        'detalle_venta': c.detalle_venta_id,
                        'puntuacion': c.puntuacion,
                        'comentario': c.comentario,
                        'fecha': str(c.fecha) if c.fecha else None
                    }

            resultado = []
            # La fecha de la experiencia es un día de Colombia: con la fecha UTC, una reserva de hoy pasaba a
            # «Realizado» desde las 7 p. m. y el turista perdía el acceso al mapa el mismo día.
            from .vistas_recorridos import fecha_de_hoy
            hoy = fecha_de_hoy()
            detalles_a_actualizar = []

            for detalle in detalles:
                paquete = paquetes_map.get(detalle.paquete_id)
                if not paquete:
                    continue

                fecha_actividad = reservas_fecha_map.get((paquete.id, detalle.venta_id))
                if not fecha_actividad and paquete.fecha_realizacion:
                    fecha_actividad = str(paquete.fecha_realizacion)

                estado_raw = detalle.estado
                if estado_raw == 'Confirmado':
                    if fecha_actividad:
                        try:
                            from datetime import date as dt
                            fa = dt.fromisoformat(fecha_actividad)
                            if fa < hoy:
                                estado_semantico = 'Realizado'
                                detalle.estado = 'Realizado'
                                detalles_a_actualizar.append(detalle)
                            else:
                                estado_semantico = 'Confirmado'
                        except Exception:
                            estado_semantico = 'Confirmado'
                    else:
                        estado_semantico = 'Confirmado'
                elif estado_raw == 'Cancelado':
                    estado_semantico = 'Cancelado'
                elif estado_raw == 'Rechazado':
                    estado_semantico = 'Rechazado'
                else:
                    estado_semantico = estado_raw

                imagen_portada = None
                imagenes = list(paquete.imagen_paquete.all())
                portadas = [img for img in imagenes if img.es_portada]
                portada = portadas[0] if portadas else (imagenes[0] if imagenes else None)
                if portada and portada.imagen:
                    imagen_portada = portada.imagen.url

                requerimientos = ''
                viajeros_lista = []
                novedades = detalle.venta.novedades_turistas or []
                if novedades and isinstance(novedades, list):
                    for v in novedades:
                        if isinstance(v, dict):
                            viajeros_lista.append({
                                'nombres':   v.get('nombres', ''),
                                'apellidos': v.get('apellidos', ''),
                                'tipo_doc':  v.get('tipo_doc', ''),
                                'num_doc':   v.get('num_doc', ''),
                                'edad':      v.get('edad', ''),
                                'novedades': v.get('novedades', '') or v.get('novedad', ''),
                            })
                    if viajeros_lista:
                        requerimientos = viajeros_lista[0].get('novedades', '')

                calif_data = calificaciones_map.get(detalle.id, None)
                p_unit = float(detalle.precio_unitario) if detalle.precio_unitario else 0.0
                cant = detalle.cantidad or 1
                precio_total_decimal = (detalle.precio_unitario or Decimal('0.00')) * cant

                politica_cancelacion = None
                if fecha_actividad:
                    try:
                        fa_obj = date_type.fromisoformat(fecha_actividad)
                        if fa_obj >= hoy:
                            from .operaciones_pedidos import calcular_politica_cancelacion_tour
                            politica_cancelacion = calcular_politica_cancelacion_tour(
                                fa_obj,
                                precio_total=precio_total_decimal,
                                fecha_referencia=hoy,
                            )
                    except Exception:
                        politica_cancelacion = None

                resultado.append({
                    'id': detalle.id,
                    'venta_id': detalle.venta.id if detalle.venta else None,
                    'paquete_id': paquete.id,
                    'nombre': paquete.nombre,
                    'imagen': imagen_portada,
                    'agencia': paquete.agencia.nombre_agencia if (paquete.agencia and hasattr(paquete.agencia, 'nombre_agencia')) else '',
                    'ubicacion': paquete.ubicacion,
                    # Punto de encuentro, para guardar el mapa del recorrido y usarlo sin conexión.
                    'latitud': float(paquete.latitud) if paquete.latitud is not None else None,
                    'longitud': float(paquete.longitud) if paquete.longitud is not None else None,
                    'fecha_actividad': fecha_actividad,
                    'cantidad': cant,
                    'precio_unitario': str(p_unit),
                    'precio_total': str(round(p_unit * cant, 2)),
                    'estado': estado_semantico,
                    'calificacion': calif_data,
                    'requerimientos': requerimientos,
                    'viajeros': viajeros_lista,
                    'fecha_compra': str(timezone.localdate(detalle.venta.fecha)) if (detalle.venta and detalle.venta.fecha) else '',
                    'politica_cancelacion': politica_cancelacion,
                })

            if detalles_a_actualizar:
                Detalles_Venta.objects.bulk_update(detalles_a_actualizar, ['estado'])

            return Response(resultado, status=status.HTTP_200_OK)

        except (Http404, APIException):
            raise
        except Exception as e:
            logger.error('Error interno de operación')
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CancelarReservaView(APIView):
    permission_classes = [IsTurista]
    """
    PATCH /api/mis-reservas/<pk>/cancelar/
    Cancela una reserva de paquete turístico del turista autenticado si
    fecha_actividad >= hoy (America/Bogota), libera cupos inmediatamente y
    calcula el reembolso estimado según la política vigente.
    """

    def patch(self, request, pk):
        from .operaciones_pedidos import cancelar_tour, calcular_politica_cancelacion_tour
        detalle = cancelar_tour(pk, request.user)
        reserva = ReservaFecha.objects.filter(venta=detalle.venta, paquete_id=detalle.paquete_id).first()
        fecha_act = reserva.fecha if reserva else detalle.paquete.fecha_realizacion
        politica = calcular_politica_cancelacion_tour(
            fecha_act,
            precio_total=(detalle.precio_unitario or Decimal('0.00')) * (detalle.cantidad or 1),
        )
        pct = politica['porcentaje_reembolso']
        if pct > 0:
            mensaje = f"Reserva cancelada y cupos liberados. Devolución estimada: {pct}% (requiere conciliación)."
        else:
            mensaje = "Reserva cancelada y cupos liberados. Sin reembolso por cancelación con menos de 7 días de anticipación."

        return Response({
            'exito': True,
            'cupos_restaurados': True,
            'dias_anticipacion': politica['dias_anticipacion'],
            'porcentaje_reembolso': pct,
            'monto_reembolso_estimado': politica['monto_reembolso_estimado'],
            'requiere_conciliacion': pct > 0,
            'mensaje': mensaje,
        })


class GestionLogisticaAgenciaAPIView(APIView):
    permission_classes = [IsAgencia]
    """
    GET /api/agencia/gestion-logistica/
    Retorna la data logística específica para Agencias (Tours).
    """

    def get(self, request):
        user = request.user
        try:
            if not hasattr(user, 'agencia'):
                return Response({'error': 'Perfil de agencia no encontrado.'}, status=status.HTTP_403_FORBIDDEN)

            paquetes_list = []
            reservas_agrupadas = []
            rechazados_agrupados = []
            cancelaciones_list = []

            # 1. Listado de paquetes de la agencia
            paquetes_obj = PaqueteTuristico.objects.filter(agencia_id=user.pk)
            hoy = timezone.localdate()
            for p in paquetes_obj:
                cupos = calcular_cupos_disponibles(p, hoy)
                paquetes_list.append({
                    'id': p.id,
                    'nombre': p.nombre,
                    'activo': p.activo,
                    'cupos_disponibles': cupos
                })

            # 2. Reservas Agrupadas
            detalles_dict = {}
            detalles_qs = Detalles_Venta.objects.filter(
                paquete__in=paquetes_obj.values_list('id', flat=True),
                venta__estado_pago='Pagado',
            )
            for det in detalles_qs:
                detalles_dict[(det.venta_id, det.paquete_id)] = det

            reservas_query = ReservaFecha.objects.filter(
                paquete__agencia_id=user.pk,
                venta__estado_pago='Pagado',
            ).select_related('paquete', 'venta', 'venta__usuario').order_by('fecha')
            
            agrupado_por_pk = {}
            agrupado_por_pk_rechazados = {}
            procesados = set()

            for res in reservas_query:
                pk_id = res.paquete.id
                detalle = detalles_dict.get((res.venta.id, pk_id))
                
                estado_item = detalle.estado if detalle else 'Confirmado'
                precio_item = float(detalle.precio_unitario) if detalle else float(res.paquete.precio)
                detalle_id = detalle.id if detalle else None

                is_rejected = (estado_item in ['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'])
                current_agrupado = agrupado_por_pk_rechazados if is_rejected else agrupado_por_pk

                if pk_id not in current_agrupado:
                    portada_obj = DestinoTuristico.objects.filter(paquete_id=pk_id, es_portada=True).first()
                    if not portada_obj:
                        portada_obj = DestinoTuristico.objects.filter(paquete_id=pk_id).first()
                    
                    current_agrupado[pk_id] = {
                        'paquete': {
                            'id': pk_id,
                            'nombre': res.paquete.nombre,
                            'portada': portada_obj.imagen.url if portada_obj and hasattr(portada_obj.imagen, 'url') else None,
                            'capacidad': res.paquete.capacidad,
                        },
                        'totalReservas': 0,
                        'reservasPorFecha': {}
                    }
                
                fecha_str = str(res.fecha)
                if fecha_str not in current_agrupado[pk_id]['reservasPorFecha']:
                    current_agrupado[pk_id]['reservasPorFecha'][fecha_str] = {
                        'fecha': fecha_str,
                        'totalTuristas': 0,
                        'turistas': []
                    }
                
                novedades = res.venta.novedades_turistas
                if isinstance(novedades, str):
                    try: novedades = json.loads(novedades)
                    except: novedades = []
                
                if not isinstance(novedades, list) or not novedades:
                    novedades = [{'nombres': res.venta.usuario.first_name, 'apellidos': res.venta.usuario.last_name, 'num_doc': 'N/A'}]

                for i, nov in enumerate(novedades):
                    comprador_foto = None
                    if i == 0:
                        v_u = res.venta.usuario
                        if hasattr(v_u, 'turista') and v_u.turista.foto_perfil: comprador_foto = v_u.turista.foto_perfil.url

                    # Determinación de tipo de usuario
                    user_obj = res.venta.usuario
                    tipo_u = 'Turista'
                    id_u = 'N/A'
                    comprador_nombre = f"{nov.get('nombres', '')} {nov.get('apellidos', '')}".strip() or res.venta.usuario.username
                    
                    if i == 0: # Solo para el comprador principal verificamos el tipo profundo
                        if hasattr(user_obj, 'agencia'):
                            tipo_u = 'Agencia'
                            id_u = user_obj.agencia.nit or 'N/A'
                            comprador_nombre = user_obj.agencia.nombre_agencia
                        elif hasattr(user_obj, 'turista'):
                            tipo_u = 'Turista'
                            id_u = user_obj.turista.numero_identidad
                        
                    viajero_data = {
                        'id_transaccion': f"{res.venta.id}",
                        'nombre': comprador_nombre,
                        'identificacion': nov.get('num_doc') if nov.get('num_doc') and nov.get('num_doc') != 'N/A' else id_u,
                        'contacto': res.venta.usuario.email if i == 0 else 'N/A',
                        'es_comprador': (i == 0),
                        'rol': 'Comprador' if i == 0 else 'Pasajero',
                        'tipo_usuario': tipo_u,
                        'foto': comprador_foto,
                        'cupos': 1,
                        'monto_total': float(precio_item * detalle.cantidad) if (i == 0 and detalle) else 0,
                        'id_detalle': detalle_id,
                        'estado': estado_item
                    }
                    current_agrupado[pk_id]['reservasPorFecha'][fecha_str]['turistas'].append(viajero_data)

                current_agrupado[pk_id]['reservasPorFecha'][fecha_str]['totalTuristas'] += res.cantidad
                current_agrupado[pk_id]['totalReservas'] += res.cantidad
                procesados.add((res.venta.id, pk_id))

            # Barrido de seguridad para rechazados sin ReservaFecha
            for (v_id, p_id), det in detalles_dict.items():
                estado_det = str(det.estado).strip().title()
                if estado_det in ['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'] and (v_id, p_id) not in procesados:
                    if p_id not in agrupado_por_pk_rechazados:
                        pk_obj = next((p for p in paquetes_obj if p.id == p_id), None)
                        if not pk_obj: continue
                        portada_obj = DestinoTuristico.objects.filter(paquete_id=p_id, es_portada=True).first() or DestinoTuristico.objects.filter(paquete_id=p_id).first()
                        agrupado_por_pk_rechazados[p_id] = {
                            'paquete': {
                                'id': p_id,
                                'nombre': pk_obj.nombre,
                                'portada': portada_obj.imagen.url if portada_obj and hasattr(portada_obj.imagen, 'url') else None,
                                'capacidad': pk_obj.capacidad,
                            },
                            'totalReservas': 0,
                            'reservasPorFecha': {}
                        }
                    
                    f_res = str(det.fecha_reserva if hasattr(det, 'fecha_reserva') and det.fecha_reserva else timezone.localdate(det.venta.fecha))
                    if f_res not in agrupado_por_pk_rechazados[p_id]['reservasPorFecha']:
                        agrupado_por_pk_rechazados[p_id]['reservasPorFecha'][f_res] = {'fecha': f_res, 'totalTuristas': 0, 'turistas': []}
                    
                    v_u = det.venta.usuario
                    viajero_data = {
                        'id_transaccion': f"{det.venta.id}",
                        'nombre': f"{v_u.first_name} {v_u.last_name}".strip() or v_u.username,
                        'identificacion': 'N/A',
                        'contacto': v_u.email,
                        'es_comprador': True,
                        'rol': 'Comprador',
                        'foto': v_u.turista.foto_perfil.url if hasattr(v_u, 'turista') and v_u.turista.foto_perfil else None,
                        'cupos': det.cantidad,
                        'monto_total': float(det.precio_unitario * det.cantidad),
                        'id_detalle': det.id,
                        'estado': estado_det
                    }
                    agrupado_por_pk_rechazados[p_id]['reservasPorFecha'][f_res]['turistas'].append(viajero_data)
                    agrupado_por_pk_rechazados[p_id]['reservasPorFecha'][f_res]['totalTuristas'] += det.cantidad
                    agrupado_por_pk_rechazados[p_id]['totalReservas'] += det.cantidad

            for pk_data in agrupado_por_pk.values():
                pk_data['reservasPorFecha'] = sorted(pk_data['reservasPorFecha'].values(), key=lambda x: x['fecha'])
                if pk_data['totalReservas'] > 0: reservas_agrupadas.append(pk_data)

            for pk_data in agrupado_por_pk_rechazados.values():
                pk_data['reservasPorFecha'] = sorted(pk_data['reservasPorFecha'].values(), key=lambda x: x['fecha'])
                if pk_data['totalReservas'] > 0: rechazados_agrupados.append(pk_data)

            # 3. Bitácora de Cancelaciones
            detalles_cancelados = Detalles_Venta.objects.filter(
                paquete__in=paquetes_obj.values_list('id', flat=True),
                venta__estado_pago='Pagado',
                estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'],
            ).select_related('venta')
            for dc in detalles_cancelados:
                p_info = next((p for p in paquetes_list if p['id'] == dc.paquete_id), None)
                reserva_fecha = ReservaFecha.objects.filter(venta=dc.venta, paquete_id=dc.paquete_id).first()
                precio_total_item = float((dc.precio_unitario or Decimal('0.00')) * (dc.cantidad or 1))
                if dc.estado == 'Rechazado':
                    cancelado_por = 'Agencia'
                    porcentaje_reembolso = 100
                    monto_reembolso = precio_total_item
                elif dc.estado in ('Reembolso', 'Reembolsado'):
                    cancelado_por = 'Pasarela'
                    porcentaje_reembolso = 100
                    monto_reembolso = precio_total_item
                else:
                    cancelado_por = 'Turista'
                    porcentaje_reembolso = None
                    monto_reembolso = None
                cancelaciones_list.append({
                    'id_reserva': f"{dc.venta.id}",
                    'paquete_nombre': p_info['nombre'] if p_info else "Paquete",
                    'fecha_salida': str(reserva_fecha.fecha) if reserva_fecha else "N/A",
                    'fecha_cancelacion': str(timezone.localdate(dc.venta.fecha)),
                    'estado': dc.estado,
                    'cancelado_por': cancelado_por,
                    'porcentaje_reembolso': porcentaje_reembolso,
                    'monto_reembolso': monto_reembolso,
                })
            cancelaciones_list = sorted(cancelaciones_list, key=lambda x: x['fecha_salida'], reverse=True)

            return Response({
                'paquetes': paquetes_list,
                'reservasAgrupadas': reservas_agrupadas,
                'rechazadosAgrupados': rechazados_agrupados,
                'cancelaciones': cancelaciones_list
            }, status=status.HTTP_200_OK)
        except (Http404, APIException):
            raise
        except Exception as e:
            logger.error('Error interno de operación')
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GestionLogisticaProveedorAPIView(APIView):
    permission_classes = [IsProveedor]
    """
    GET /api/proveedor/gestion-logistica/
    Retorna la data logística específica para Proveedores (Productos).
    """

    def get(self, request):
        user = request.user
        try:
            if not hasattr(user, 'proveedor'):
                return Response({'error': 'Perfil de proveedor no encontrado.'}, status=status.HTTP_403_FORBIDDEN)

            paquetes_list = []
            reservas_agrupadas = []
            rechazados_agrupados = []
            cancelaciones_list = []

            productos_obj = Productos.objects.filter(proveedor_id=user.pk)
            for prod in productos_obj:
                paquetes_list.append({
                    'id': prod.id,
                    'nombre': prod.nombre,
                    'activo': prod.disponible,
                    'cupos_disponibles': prod.stock
                })
            
            ventas_prod = Detalles_Venta.objects.filter(
                producto__in=productos_obj.values_list('id', flat=True),
                venta__estado_pago='Pagado',
            ).select_related('venta', 'venta__usuario')

            from django.utils import timezone
            from datetime import timedelta
            
            # --- SIMULACIÓN DE ESTADOS EN TIEMPO REAL ---
            STATE_TIMELINE = [
                ('Pendiente de Empaque', timedelta(hours=0)),
                ('Enviado', timedelta(hours=15)),
                ('En Tránsito', timedelta(hours=30)),
                ('Entregado', timedelta(hours=45))
            ]
            TERMINAL_STATES = ['Cancelado', 'Rechazado', 'Reembolsado', 'Devuelto']
            STATE_INDICES = {s[0]: i for i, s in enumerate(STATE_TIMELINE)}
            now = timezone.now()

            agrupado_por_prod = {}
            agrupado_por_prod_rechazados = {}

            for vp in ventas_prod:
                prod_id = vp.producto_id
                prod_obj = next((p for p in productos_obj if p.id == prod_id), None)
                if not prod_obj: continue

                is_rejected_p = (vp.estado in ['Cancelado', 'Rechazado', 'Reembolsado', 'Devuelto'])
                current_ag_p = agrupado_por_prod_rechazados if is_rejected_p else agrupado_por_prod

                if prod_id not in current_ag_p:
                    current_ag_p[prod_id] = {
                        'paquete': {'id': prod_id, 'nombre': prod_obj.nombre},
                        'totalReservas': 0,
                        'reservasPorFecha': {}
                    }
                
                fecha_str = str(timezone.localdate(vp.venta.fecha))
                if fecha_str not in current_ag_p[prod_id]['reservasPorFecha']:
                     current_ag_p[prod_id]['reservasPorFecha'][fecha_str] = {'fecha': fecha_str, 'totalTuristas': 0, 'turistas': []}
                
                # Determinación de tipo de usuario y datos reales
                v_u = vp.venta.usuario
                tipo_u = 'Turista'
                id_u = 'N/A'
                nombre_u = f"{v_u.first_name} {v_u.last_name}".strip() or v_u.username
                
                if hasattr(v_u, 'agencia'):
                    tipo_u = 'Agencia'
                    id_u = v_u.agencia.nit or 'N/A'
                    nombre_u = v_u.agencia.nombre_agencia
                elif hasattr(v_u, 'turista'):
                    tipo_u = 'Turista'
                    id_u = v_u.turista.numero_identidad
                
                turista_data = {
                    'id_transaccion': f"{vp.venta.id}",
                    'nombre': nombre_u,
                    'identificacion': id_u,
                    'contacto': v_u.email,
                    'envio': {
                        'nombre': vp.venta.envio_nombre,
                        'telefono': vp.venta.envio_telefono,
                        'direccion': vp.venta.envio_direccion,
                        'apto': vp.venta.envio_apto,
                        'ciudad': vp.venta.envio_ciudad,
                    },
                    'producto_nombre': prod_obj.nombre,
                    'cupos': vp.cantidad,
                    'monto_total': float(vp.precio_unitario * vp.cantidad),
                    'id_detalle': vp.id,
                    'estado': vp.estado,
                    'es_comprador': True,
                    'tipo_usuario': tipo_u,
                    'rol': 'Cliente'
                }
                current_ag_p[prod_id]['reservasPorFecha'][fecha_str]['turistas'].append(turista_data)
                current_ag_p[prod_id]['reservasPorFecha'][fecha_str]['totalTuristas'] += vp.cantidad
                current_ag_p[prod_id]['totalReservas'] += vp.cantidad

            for pr_data in agrupado_por_prod.values():
                pr_data['reservasPorFecha'] = sorted(pr_data['reservasPorFecha'].values(), key=lambda x: x['fecha'], reverse=True)
                reservas_agrupadas.append(pr_data)

            for pr_data in agrupado_por_prod_rechazados.values():
                pr_data['reservasPorFecha'] = sorted(pr_data['reservasPorFecha'].values(), key=lambda x: x['fecha'], reverse=True)
                rechazados_agrupados.append(pr_data)

            return Response({
                'paquetes': paquetes_list, # El frontend espera 'paquetes' para el listado general
                'reservasAgrupadas': reservas_agrupadas,
                'rechazadosAgrupados': rechazados_agrupados,
                'cancelaciones': cancelaciones_list
            }, status=status.HTTP_200_OK)
        except (Http404, APIException):
            raise
        except Exception as e:
            logger.error('Error interno de operación')
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GestionAnularReservaAgenciaAPIView(APIView):
    permission_classes = [IsAgencia]
    """
    POST /api/agencia/gestion-logistica/anular/
    Una agencia anula una reserva de tour.
    """

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        from .operaciones_pedidos import cancelar_tour
        detalle = cancelar_tour(request.data.get('id_detalle'), request.user, agencia=True)
        return Response({'mensaje': 'Reserva rechazada.', 'estado': detalle.estado})


class GestionAnularReservaProveedorAPIView(APIView):
    permission_classes = [IsProveedor]
    """
    POST /api/proveedor/gestion-logistica/anular/
    Un proveedor anula una venta de producto.
    """

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        from .operaciones_pedidos import cambiar_producto
        detalle = cambiar_producto(request.data.get('id_detalle'), request.user, 'Rechazado', proveedor=True)
        return Response({'mensaje': 'Estado actualizado.', 'estado': detalle.estado})


class GestionActualizarEstadoPedidoAPIView(APIView):
    permission_classes = [IsProveedor]
    """
    POST /api/proveedor/gestion-logistica/actualizar-estado/
    Un proveedor actualiza el estado de un pedido (envío).
    """

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        from .operaciones_pedidos import cambiar_producto
        detalle = cambiar_producto(request.data.get('id_detalle'), request.user, request.data.get('estado'), proveedor=True)
        return Response({'mensaje': 'Estado actualizado.', 'estado': detalle.estado})


class MisProductosTuristaView(APIView):
    permission_classes = [IsComprador]
    """
    GET /api/mis-productos/
    Devuelve todos los pedidos de productos del turista/usuario autenticado.
    Aplica la misma simulación de estados en tiempo real que el panel del proveedor.
    """

    STATE_TIMELINE = [
        ('Pendiente de Empaque', 0),
        ('Enviado',              15),
        ('En Tránsito',         30),
        ('Llegó',               40),
        ('Entregado',           45),
    ]
    TERMINAL_STATES = {'Cancelado', 'Rechazado', 'Reembolsado', 'Devuelto'}

    def _simular_estado(self, detalle, now):
        """Calcula el estado esperado según las horas transcurridas SIN PERSISTIR (Solo Informativo)."""
        if detalle.estado in self.TERMINAL_STATES:
            return detalle.estado

        hours_passed = (now - detalle.venta.fecha).total_seconds() / 3600
        expected = 'Pendiente de Empaque'
        for state_name, threshold in self.STATE_TIMELINE:
            if hours_passed >= threshold:
                expected = state_name

        # SOLO retornamos el estado esperado si el actual es inferior, 
        # pero SIN GUARDAR en DB para respetar la gestión manual del proveedor.
        # Si el usuario quiere ver "Estado Real (DB)", devolvemos detalle.estado.
        return detalle.estado

    def _next_state_info(self, current_state, hours_passed):
        """Devuelve el nombre del próximo estado y las horas restantes para llegar."""
        names  = [s[0] for s in self.STATE_TIMELINE]
        thresholds = [s[1] for s in self.STATE_TIMELINE]
        if current_state in self.TERMINAL_STATES:
            return None, None
        try:
            idx = names.index(current_state)
        except ValueError:
            return None, None
        if idx + 1 >= len(self.STATE_TIMELINE):
            return None, None
        next_name      = self.STATE_TIMELINE[idx + 1][0]
        next_threshold = thresholds[idx + 1]
        hours_remaining = max(0, round(next_threshold - hours_passed, 1))
        return next_name, hours_remaining

    def get(self, request):
        from django.utils import timezone
        user = request.user
        try:
            if not (
                Turista.objects.filter(pk=user.pk).exists() or
                hasattr(user, 'agencia')
            ):
                pass  # Permitimos a todos los usuarios ver sus pedidos de productos

            detalles = list(
                Detalles_Venta.objects
                .filter(venta__usuario=user, producto__isnull=False, venta__estado_pago='Pagado')
                .select_related('venta', 'venta__usuario')
                .order_by('-venta__fecha')
            )

            if not detalles:
                return Response([], status=status.HTTP_200_OK)

            prod_ids = list(set(d.producto_id for d in detalles if d.producto_id))
            prods_map = {}
            img_map = {}

            if prod_ids:
                prods_map = {
                    p.id: p for p in Productos.objects.filter(pk__in=prod_ids).prefetch_related('imagen_producto')
                }
                for p_id, p in prods_map.items():
                    imagenes = list(p.imagen_producto.all())
                    portadas = [img for img in imagenes if img.es_portada]
                    portada = portadas[0] if portadas else (imagenes[0] if imagenes else None)
                    if portada and portada.imagen:
                        img_map[p_id] = portada.imagen.url

            now     = timezone.now()
            result  = []

            for det in detalles:
                estado = self._simular_estado(det, now)
                hours_passed = (now - det.venta.fecha).total_seconds() / 3600 if (det.venta and det.venta.fecha) else 0

                prod = prods_map.get(det.producto_id)
                portada = img_map.get(det.producto_id, None)

                next_state, hours_remaining = self._next_state_info(estado, hours_passed)

                names = [s[0] for s in self.STATE_TIMELINE]
                progress_idx = names.index(estado) if estado in names else 0

                p_unit = float(det.precio_unitario) if det.precio_unitario else 0.0
                cant = det.cantidad or 1

                result.append({
                    'id_detalle':       det.id,
                    'id_transaccion':   f'TRX-{det.venta.id}' if det.venta else 'TRX-0',
                    'producto_id':      det.producto_id,
                    'producto_nombre':  prod.nombre if prod else '—',
                    'producto_imagen':  portada,
                    'cantidad':         cant,
                    'precio_unitario':  str(p_unit),
                    'precio_total':     str(round(p_unit * cant, 2)),
                    'estado':           estado,
                    'estado_idx':       progress_idx,
                    'fecha_pedido':     timezone.localtime(det.venta.fecha).isoformat() if (det.venta and det.venta.fecha) else '',
                    'envio': {
                        'nombre': det.venta.envio_nombre if det.venta else '',
                        'telefono': det.venta.envio_telefono if det.venta else '',
                        'direccion': det.venta.envio_direccion if det.venta else '',
                        'apto': det.venta.envio_apto if det.venta else '',
                        'ciudad': det.venta.envio_ciudad if det.venta else '',
                    },
                    'horas_transcurridas': round(hours_passed, 1),
                    'proximo_estado':      next_state,
                    'horas_para_proximo':  hours_remaining,
                    'es_terminal':         estado in self.TERMINAL_STATES,
                })

            return Response(result, status=status.HTTP_200_OK)

        except (Http404, APIException):
            raise
        except Exception as e:
            logger.error('Error interno de operación')
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SolicitarDevolucionAPIView(APIView):
    permission_classes = [IsComprador]
    """
    POST /api/mis-productos/devolucion/
    Permite al turista solicitar la devolución de un producto entregado.
    """

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        from .operaciones_pedidos import cambiar_producto
        detalle = cambiar_producto(request.data.get('id_detalle'), request.user, 'Devuelto', proveedor=False)
        return Response({'mensaje': 'Estado actualizado.', 'estado': detalle.estado})


class CancelarPedidoTuristaAPIView(APIView):
    permission_classes = [IsComprador]
    """
    POST /api/mis-productos/cancelar/
    Permite al turista cancelar un pedido que está en 'Pendiente de Empaque'.
    """

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        from .operaciones_pedidos import cambiar_producto
        detalle = cambiar_producto(request.data.get('id_detalle'), request.user, 'Cancelado', proveedor=False)
        return Response({'mensaje': 'Estado actualizado.', 'estado': detalle.estado})


class GestionAnularSalidaAgenciaAPIView(APIView):
    permission_classes = [IsAgencia]
    """
    POST /api/agencia/gestion-logistica/anular-salida/
    Anula todas las reservas de un paquete en una fecha específica.
    """

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        from .compras import entero_positivo
        from .operaciones_pedidos import cancelar_tour

        raw_fecha = request.data.get('fecha', '')
        try:
            if not isinstance(raw_fecha, str):
                raise ValueError
            fecha = date.fromisoformat(raw_fecha.strip())
        except (ValueError, TypeError):
            raise ValidationError({'error': 'Fecha inválida.'})
        if fecha < timezone.localdate():
            raise ValidationError({'error': 'La reserva ya finalizó.'})

        paquete_id = entero_positivo(request.data.get('paquete_id'), 2147483647)
        paquete = get_object_or_404(PaqueteTuristico, pk=paquete_id, agencia_id=request.user.pk)
        ventas = ReservaFecha.objects.filter(
            paquete=paquete,
            fecha=fecha,
            venta__estado_pago__in=('Pagado', 'Simulado'),
        ).values_list('venta_id', flat=True)
        detalles = list(
            Detalles_Venta.objects.filter(
                venta_id__in=ventas,
                paquete=paquete.pk,
                estado='Confirmado',
                venta__estado_pago__in=('Pagado', 'Simulado'),
            ).select_related('venta')
        )
        with transaction.atomic():
            for ident in sorted({request.user.pk} | {d.venta.usuario_id for d in detalles}):
                Usuario.objects.select_for_update().get(pk=ident)
            for detalle in detalles:
                cancelar_tour(detalle.pk, request.user, agencia=True)
        return Response({'mensaje': 'Salida anulada.', 'reservas': len(detalles)})

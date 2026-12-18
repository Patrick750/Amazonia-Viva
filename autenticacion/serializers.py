import re
from rest_framework import serializers
from rest_framework.exceptions import APIException
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.conf import settings
from .models import *
from django.contrib.auth.models import Group
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from django.db.models import Sum
from django.utils.dateparse import parse_date
from .uploads import validar_archivo_imagen

NIT_RUT_REGEX = re.compile(r'^\d{6,12}(-\d)?$')
RNT_REGEX = re.compile(r'^\d{4,10}$')


def _normalizar_doc_legal(value):
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned if cleaned else None


def calcular_cupos_disponibles(paquete, fecha=None):
    """Calcula cupos disponibles para un paquete en una fecha dada.
    Si el paquete es fijo, usa su propia fecha. Si es flexible, requiere una fecha."""
    if not fecha and paquete.tipo_paquete == 'fijo':
        fecha = paquete.fecha_realizacion
    if not fecha:
        return paquete.capacidad  # flexible sin fecha consultada = capacidad completa
    
    # Solo contamos reservas de ventas que están 'Completado'
    # Y cuyos detalles no estén Cancelados o Rechazados
    from .models import Detalles_Venta
    
    detalles_excluidos = Detalles_Venta.objects.filter(
        paquete=paquete.id,
        estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado']
    ).values_list('venta_id', flat=True)

    reservas = ReservaFecha.objects.filter(
        paquete=paquete, 
        fecha=fecha,
        venta__estado__in=['Completado', 'Pendiente']
    ).exclude(venta_id__in=detalles_excluidos).aggregate(
        total=Sum('cantidad')
    )['total'] or 0
    return max(0, paquete.capacidad - reservas)

class CategoriaPaqueteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaPaquete
        fields = '__all__'

class CategoriaProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorias
        fields = '__all__'

class EmailNormalizationMixin:
    def validate_email(self, value):
        email = (value or '').strip().lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('Este correo electrónico ya está registrado.')
        return email


class PasswordValidationMixin:
    def validate_acepta_terminos(self, value):
        if value is not True:
            raise serializers.ValidationError(
                'Debes aceptar los Términos y Condiciones y la Política de Privacidad.'
            )
        return value

    def validate(self, attrs):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError
        attrs = super().validate(attrs)
        try:
            validate_password(attrs.get('password'), Usuario(**{k: attrs[k] for k in ('username', 'email', 'first_name', 'last_name') if k in attrs}))
        except ValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)})
        return attrs


class AgenciaSerializer(EmailNormalizationMixin, PasswordValidationMixin, serializers.ModelSerializer):
    acepta_terminos = serializers.BooleanField(write_only=True, required=True)

    class Meta:
        model = Agencia
        extra_kwargs = {'password': {'write_only': True}}
        fields = ['id', 'nombre_agencia', 'username', 'email', 'numero_telefonico', 'password', 'acepta_terminos']

    def create(self, validated_data):
        validated_data.pop('acepta_terminos', None)
        validated_data['terminos_aceptados_en'] = timezone.now()
        password = validated_data.pop('password')
        agencia = Agencia(**validated_data)
        agencia.set_password(password)
        agencia.save()

        grupo, _ = Group.objects.get_or_create(name='agencia')
        agencia.groups.add(grupo)
        return agencia
    

class ProveedorSerializers(EmailNormalizationMixin, PasswordValidationMixin, serializers.ModelSerializer):
    acepta_terminos = serializers.BooleanField(write_only=True, required=True)

    class Meta:
        model = Proveedor
        extra_kwargs = {'password': {'write_only': True}}
        fields = ['id', 'nombre_empresa', 'username', 'email', 'numero_telefonico', 'password', 'acepta_terminos']

    def create(self, validated_data):
        validated_data.pop('acepta_terminos', None)
        validated_data['terminos_aceptados_en'] = timezone.now()
        password = validated_data.pop('password')
        proveedor = Proveedor(**validated_data)
        proveedor.set_password(password)
        proveedor.save()

        grupo, _ = Group.objects.get_or_create(name='proveedor')
        proveedor.groups.add(grupo)
        return proveedor
    
class TuristaSerializers(EmailNormalizationMixin, PasswordValidationMixin, serializers.ModelSerializer):
    acepta_terminos = serializers.BooleanField(write_only=True, required=True)

    class Meta:
        model = Turista
        extra_kwargs = {'password': {'write_only': True}}
        fields = [
            'id', 'first_name', 'last_name', 'username', 'fecha_nacimiento',
            'numero_identidad', 'email', 'numero_telefonico', 'password', 'acepta_terminos',
        ]

    def create(self, validated_data):
        validated_data.pop('acepta_terminos', None)
        validated_data['terminos_aceptados_en'] = timezone.now()
        password = validated_data.pop('password')
        turista = Turista(**validated_data)
        turista.set_password(password)
        turista.save()

        grupo, _ = Group.objects.get_or_create(name='turista')
        turista.groups.add(grupo)
        return turista


class EmailNotVerifiedError(APIException):
    status_code = 403
    default_code = 'email_not_verified'
    default_detail = 'Debes verificar tu correo electrónico antes de iniciar sesión.'

    def __init__(self, detail=None, code=None):
        super().__init__(detail=detail, code=code)
        if isinstance(detail, dict):
            for key, value in detail.items():
                if isinstance(value, bool):
                    self.detail[key] = value


#Serializador del login
class SerializersLogin(TokenObtainPairSerializer):
    def validate(self, attrs):
        raw_email = attrs.get(self.username_field)
        if isinstance(raw_email, str):
            cleaned = raw_email.strip()
            matched_email = Usuario.objects.filter(email__iexact=cleaned).values_list('email', flat=True).first()
            attrs[self.username_field] = matched_email or cleaned.lower()

        data = super().validate(attrs)

        if getattr(settings, 'EMAIL_VERIFICATION_REQUIRED', True) and not self.user.email_verificado:
            raise EmailNotVerifiedError({
                'error': 'Debes verificar tu correo electrónico antes de iniciar sesión.',
                'code': 'email_not_verified',
                'email_verificado': False,
            })

        nombre_agencia = None
        nombre_proveedor = None
        if hasattr(self.user, 'agencia'):
            nombre_agencia = self.user.agencia.nombre_agencia
        if hasattr(self.user, 'proveedor'):
            nombre_proveedor = self.user.proveedor.nombre_empresa

        data['usuario'] = {
            'nombre_empresa': nombre_proveedor,
            'nombre_agencia': nombre_agencia,
            'username': self.user.username,
            'nombre': self.user.first_name,
            'apellido': self.user.last_name,
            'email': self.user.email,
            'email_verificado': self.user.email_verificado,
            'group': self.user.groups.first().name if self.user.groups.exists() else None
        }
        return data


class VerificarEmailTokenSerializer(serializers.Serializer):
    token = serializers.CharField(required=True, allow_blank=False, trim_whitespace=True)


class EmailSolicitudSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        return (value or '').strip().lower()


class ConfirmarResetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField(required=True, allow_blank=False, trim_whitespace=True)
    token = serializers.CharField(required=True, allow_blank=False, trim_whitespace=True)
    new_password = serializers.CharField(required=True, allow_blank=False, write_only=True)
    confirm_password = serializers.CharField(required=False, allow_blank=False, write_only=True)

    def validate(self, attrs):
        if 'confirm_password' in attrs and attrs['confirm_password'] != attrs['new_password']:
            raise serializers.ValidationError({'confirm_password': ['Las contraseñas no coinciden.']})
        return attrs


class SerializersActividades(serializers.ModelSerializer):
    class Meta:
        model = Actividad
        fields = '__all__'

class SerializersImages(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    
    def get_url(self, obj):
        # CloudinaryField tiene una propiedad .url que retorna la URL completa del CDN
        if obj.imagen:
            return obj.imagen.url
        return None

    class Meta:
        model = DestinoTuristico
        fields = ['id', 'url', 'es_portada']

class SerializersCreateNewPack(serializers.ModelSerializer):
    imagen_paquete = SerializersImages(many=True, read_only=True)
    archivos_subidos = serializers.ListField(
        child=serializers.ImageField(validators=[validar_archivo_imagen]),
        max_length=10,
        write_only=True,
        required=False,
    )
    imagenes_eliminar = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    agencia = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = PaqueteTuristico
        fields = [
            'id', 'activo', 'nombre', 'descripcion', 'precio', 'duracion', 
            'ubicacion', 'latitud', 'longitud', 'capacidad', 
            'actividades', 'itinerario', 'incluido', 
            'imagen_paquete', 'archivos_subidos', 'imagenes_eliminar', 'agencia',
            'categoria_paquete', 'fecha_realizacion', 'tipo_paquete',
            'modalidades_turismo', 'clasificacion_actividades',
            'requisitos_participantes', 'condiciones_operacion',
            'medidas_seguridad', 'informacion_sostenibilidad',
            'certificacion_aventura'
        ]
        read_only_fields = ['tipo_paquete', 'agencia']
        extra_kwargs = {'precio': {'min_value': Decimal('0.01')}, 'capacidad': {'min_value': 1}}

    def validate_modalidades_turismo(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Selecciona una o más modalidades válidas.")
        permitidas = set(
            ModalidadTurismo.objects.filter(
                activa=True,
                estandar__activo=True,
            ).values_list('codigo', flat=True)
        )
        normalizadas = list(dict.fromkeys(str(item).strip() for item in value if str(item).strip()))
        invalidas = [item for item in normalizadas if item not in permitidas]
        if invalidas:
            raise serializers.ValidationError(f"Modalidades no reconocidas: {', '.join(invalidas)}.")
        return normalizadas

    def validate(self, attrs):
        attrs = super().validate(attrs)
        actividades = attrs.get('actividades')
        if actividades is None and self.instance:
            actividades = list(self.instance.actividades.all())
        actividades = actividades or []

        activo = attrs.get('activo', self.instance.activo if self.instance else True)
        modalidades = attrs.get(
            'modalidades_turismo',
            self.instance.modalidades_turismo if self.instance else []
        )
        clasificaciones = attrs.get(
            'clasificacion_actividades',
            self.instance.clasificacion_actividades if self.instance else []
        )
        certificacion = attrs.get(
            'certificacion_aventura',
            self.instance.certificacion_aventura if self.instance else {}
        )

        if not isinstance(clasificaciones, list):
            raise serializers.ValidationError({
                'clasificacion_actividades': 'La clasificación debe ser una lista por actividad.'
            })
        if not isinstance(certificacion, dict):
            raise serializers.ValidationError({
                'certificacion_aventura': 'La certificación debe tener un formato válido.'
            })
        if self.instance is None and not modalidades:
            raise serializers.ValidationError({
                'modalidades_turismo': 'Selecciona al menos una modalidad para el paquete.'
            })

        seleccionadas = {actividad.pk: actividad for actividad in actividades}
        normalizadas = []
        vistas = set()
        errores_clasificacion = []
        for item in clasificaciones:
            if not isinstance(item, dict):
                errores_clasificacion.append('Cada clasificación debe ser un objeto.')
                continue
            try:
                actividad_id = int(item.get('actividad_id'))
            except (TypeError, ValueError):
                errores_clasificacion.append('Hay una clasificación sin actividad válida.')
                continue
            if actividad_id not in seleccionadas:
                errores_clasificacion.append(f'La actividad {actividad_id} no está seleccionada en el paquete.')
                continue
            if actividad_id in vistas:
                errores_clasificacion.append(f'La actividad {actividad_id} tiene una clasificación duplicada.')
                continue
            vistas.add(actividad_id)
            actividad = seleccionadas[actividad_id]
            nivel = str(item.get('nivel', '')).strip()
            descripcion = str(item.get('descripcion', '')).strip()
            opciones = {str(opcion.get('value')) for opcion in actividad.opciones_dificultad if isinstance(opcion, dict)}
            if opciones and nivel not in opciones:
                errores_clasificacion.append(
                    f'El nivel indicado para {actividad.nombre} no pertenece a {actividad.sistema_dificultad}.'
                )
                continue
            if actividad.es_turismo_aventura and not (nivel or descripcion):
                errores_clasificacion.append(f'Describe la dificultad técnica de {actividad.nombre}.')
                continue
            normalizadas.append({
                'actividad_id': actividad_id,
                'sistema': actividad.sistema_dificultad,
                'nivel': nivel,
                'descripcion': descripcion,
            })

        if errores_clasificacion:
            raise serializers.ValidationError({'clasificacion_actividades': errores_clasificacion})

        aventura = [actividad for actividad in actividades if actividad.es_turismo_aventura]
        if aventura and 'aventura' not in modalidades:
            raise serializers.ValidationError({
                'modalidades_turismo': 'Incluye “Turismo de aventura” para las actividades seleccionadas.'
            })

        if activo and aventura:
            pendientes = [actividad.nombre for actividad in aventura if actividad.pk not in vistas]
            if pendientes:
                raise serializers.ValidationError({
                    'clasificacion_actividades': [
                        f"Completa la ficha técnica de {nombre}." for nombre in pendientes
                    ]
                })

            campos_operativos = {
                'requisitos_participantes': 'Indica los requisitos y restricciones de participación.',
                'condiciones_operacion': 'Describe las condiciones en las que se puede operar.',
                'medidas_seguridad': 'Describe las medidas de seguridad y respuesta.',
            }
            errores = {}
            for campo, mensaje in campos_operativos.items():
                valor = attrs.get(campo, getattr(self.instance, campo, '') if self.instance else '')
                if not str(valor).strip():
                    errores[campo] = mensaje

            if certificacion.get('estado') != 'vigente':
                errores['certificacion_aventura'] = 'Un tour de aventura activo requiere certificación vigente.'
            elif not all(str(certificacion.get(campo, '')).strip() for campo in ('organismo', 'codigo', 'vigente_hasta')):
                errores['certificacion_aventura'] = (
                    'Registra organismo, código y fecha de vigencia de la certificación.'
                )
            else:
                vigencia = parse_date(str(certificacion.get('vigente_hasta')))
                if not vigencia or vigencia < timezone.localdate():
                    errores['certificacion_aventura'] = 'La fecha de vigencia debe ser válida y no estar vencida.'
            if errores:
                raise serializers.ValidationError(errores)

        attrs['clasificacion_actividades'] = normalizadas
        return attrs

    def create(self, validated_data):
        archivos = validated_data.pop('archivos_subidos', [])
        
        actividades_data = validated_data.pop('actividades', [])
        
        paquete = PaqueteTuristico.objects.create(**validated_data)

        if actividades_data:
            paquete.actividades.set(actividades_data)

        # 2. Guardamos las imágenes
        if archivos:
            for archivo in archivos:
                DestinoTuristico.objects.create(paquete=paquete, imagen=archivo)

        return paquete

    def update(self, instance, validated_data):
        archivos = validated_data.pop('archivos_subidos', [])
        imagenes_eliminar_list = validated_data.pop('imagenes_eliminar', [])
        actividades_data = validated_data.pop('actividades', None)
        
        if imagenes_eliminar_list:
            import cloudinary.uploader
            for img_id in imagenes_eliminar_list:
                try:
                    img = DestinoTuristico.objects.get(id=img_id, paquete=instance)
                    if img.imagen:
                        cloudinary.uploader.destroy(img.imagen.public_id)
                    img.delete()
                except DestinoTuristico.DoesNotExist:
                    pass

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if actividades_data is not None:
            instance.actividades.set(actividades_data)
            
        if archivos:
            for archivo in archivos:
                DestinoTuristico.objects.create(paquete=instance, imagen=archivo)
                
        return instance

class SerializersImagenes(serializers.ModelSerializer):
    class Meta:
        model = DestinoTuristico
        fields = '__all__'

class SerializersPaquetes(serializers.ModelSerializer):
    imagen_paquete = SerializersImages(many=True, read_only=True)
    reservas_totales = serializers.SerializerMethodField()
    cupos_disponibles = serializers.SerializerMethodField()

    def get_reservas_totales(self, obj):
        if 'ventas_map' not in self.context:
            from django.db.models import Sum
            paquete_ids = [p.id for p in self.instance] if isinstance(self.instance, list) else [obj.id]
            ventas = (
                Detalles_Venta.objects.filter(paquete__in=paquete_ids, venta__estado_pago='Pagado')
                .exclude(estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'])
                .values('paquete')
                .annotate(total=Sum('cantidad'))
            )
            self.context['ventas_map'] = {v['paquete']: v['total'] for v in ventas}
        return self.context['ventas_map'].get(obj.id, 0)

    def get_cupos_disponibles(self, obj):
        if 'reservas_fecha_map' not in self.context:
            from django.db.models import Sum
            paquete_ids = [p.id for p in self.instance] if isinstance(self.instance, list) else [obj.id]
            
            # Obtener ventas canceladas/rechazadas/reembolsadas por id de paquete
            detalles_cancelados = set(
                Detalles_Venta.objects.filter(
                    paquete__in=paquete_ids,
                    estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado']
                ).values_list('venta_id', flat=True)
            )

            # Consultar reservas por fecha agregadas
            reservas = ReservaFecha.objects.filter(
                paquete_id__in=paquete_ids,
                venta__estado__in=['Completado', 'Pendiente']
            ).exclude(venta_id__in=detalles_cancelados).values('paquete_id', 'fecha').annotate(total=Sum('cantidad'))

            res_map = {}
            for r in reservas:
                pid = r['paquete_id']
                if pid not in res_map:
                    res_map[pid] = {}
                res_map[pid][r['fecha']] = r['total']
            self.context['reservas_fecha_map'] = res_map

        # Calcular cupos sin peticiones extra por iteración
        if obj.tipo_paquete == 'fijo' and obj.fecha_realizacion:
            reservado = self.context['reservas_fecha_map'].get(obj.id, {}).get(obj.fecha_realizacion, 0)
            return max(0, obj.capacidad - reservado)
        return obj.capacidad

    class Meta:
        model = PaqueteTuristico
        fields = [
            'id', 'activo', 'nombre', 'descripcion', 'precio', 
            'duracion', 'capacidad', 'ubicacion', 'itinerario', 
            'incluido', 'rating', 'agencia', 'actividades',
            'categoria_paquete', 'imagen_paquete', 'reservas_totales',
            'fecha_realizacion', 'tipo_paquete', 'cupos_disponibles',
            'modalidades_turismo', 'clasificacion_actividades',
            'requisitos_participantes', 'condiciones_operacion',
            'medidas_seguridad', 'informacion_sostenibilidad',
            'certificacion_aventura'
        ]


class SerializerCatalogoTour(serializers.ModelSerializer):
    imagen_portada = serializers.SerializerMethodField()
    nombre_agencia = serializers.CharField(source='agencia.nombre_agencia', read_only=True)
    agencia_id = serializers.ReadOnlyField(source='agencia.id')
    ciudad = serializers.CharField(source='ubicacion', read_only=True)
    nivel_riesgo = serializers.SerializerMethodField()
    num_calificaciones = serializers.SerializerMethodField()
    reservas_totales = serializers.SerializerMethodField()

    categoria_paquete_nombre = serializers.CharField(source='categoria_paquete.nombre', read_only=True)

    def get_reservas_totales(self, obj):
        resultado = (
            Detalles_Venta.objects.filter(paquete=obj.id, venta__estado_pago='Pagado')
            .exclude(estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'])
            .aggregate(total=Sum('cantidad'))
        )
        return resultado['total'] or 0

    def get_imagen_portada(self, obj):
        portada = obj.imagen_paquete.filter(es_portada=True).first()
        if not portada:
            portada = obj.imagen_paquete.first()
        if portada and portada.imagen:
            return portada.imagen.url
        return None

    def get_nivel_riesgo(self, obj):
        niveles = obj.actividades.values_list('nivel_riesgo', flat=True)
        return max(niveles) if niveles else 0

    def get_num_calificaciones(self, obj):
        from .models import ExperienciaCalificacion
        return ExperienciaCalificacion.objects.filter(
            detalle_venta__paquete=obj.id,
            detalle_venta__venta__estado_pago='Pagado',
        ).count()

    proveedor_validado = serializers.SerializerMethodField()
    documentacion_registrada = serializers.SerializerMethodField()
    cupos_disponibles = serializers.SerializerMethodField()

    def get_proveedor_validado(self, obj):
        return bool(obj.agencia.documentos_verificados_admin)

    def get_documentacion_registrada(self, obj):
        return bool(
            (obj.agencia.nit or '').strip()
            or (obj.agencia.rut or '').strip()
            or (obj.agencia.rnt or '').strip()
        )

    def get_cupos_disponibles(self, obj):
        return calcular_cupos_disponibles(obj)

    class Meta:
        model = PaqueteTuristico
        fields = [
            'id', 'nombre', 'descripcion', 'precio', 'duracion',
            'ubicacion', 'ciudad', 'rating', 'num_calificaciones',
            'imagen_portada', 'nombre_agencia', 'agencia_id', 'nivel_riesgo', 'activo',
            'categoria_paquete_nombre', 'categoria_paquete',
            'proveedor_validado', 'documentacion_registrada', 'reservas_totales',
            'fecha_realizacion', 'tipo_paquete', 'cupos_disponibles'
        ]


class SerializerCatalogoProductoImagen(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    def get_url(self, obj):
        if obj.imagen:
            return obj.imagen.url
        return None

    class Meta:
        model = ProductoImagen
        fields = ['id', 'url', 'es_portada']


class SerializerCatalogoProducto(serializers.ModelSerializer):
    imagen_portada = serializers.SerializerMethodField()
    nombre_proveedor = serializers.CharField(source='proveedor.nombre_empresa', read_only=True)
    proveedor_id = serializers.ReadOnlyField(source='proveedor.id')
    nombre_categoria = serializers.CharField(source='categorias.nombre', read_only=True)
    num_calificaciones = serializers.SerializerMethodField()
    descripcion_corta = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()
    marca = serializers.SerializerMethodField()
    modelo = serializers.SerializerMethodField()
    ventas_totales = serializers.SerializerMethodField()

    def get_ventas_totales(self, obj):
        resultado = (
            Detalles_Venta.objects.filter(producto=obj.id, venta__estado_pago='Pagado')
            .exclude(estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto'])
            .aggregate(total=Sum('cantidad'))
        )
        return resultado['total'] or 0

    def get_imagen_portada(self, obj):
        portada = obj.imagen_producto.filter(es_portada=True).first()
        if not portada:
            portada = obj.imagen_producto.first()
        if portada and portada.imagen:
            return portada.imagen.url
        return None

    proveedor_validado = serializers.SerializerMethodField()
    documentacion_registrada = serializers.SerializerMethodField()

    def get_proveedor_validado(self, obj):
        return bool(obj.proveedor.documentos_verificados_admin)

    def get_documentacion_registrada(self, obj):
        return bool((obj.proveedor.nit or '').strip() or (obj.proveedor.rut or '').strip())

    def get_num_calificaciones(self, obj):
        from .models import ExperienciaCalificacion
        return ExperienciaCalificacion.objects.filter(
            detalle_venta__producto=obj.id,
            detalle_venta__venta__estado_pago='Pagado',
        ).count()

    def get_descripcion_corta(self, obj):
        # Build a short description from caracteristicas JSON
        caract = obj.caracteristicas
        if isinstance(caract, dict):
            items = [f"{k}: {v}" for k, v in list(caract.items())[:3]]
            return ' · '.join(items) if items else 'Sin descripción'
        return 'Sin descripción'

    def get_rating(self, obj):
        return obj.rating

    def get_marca(self, obj):
        if isinstance(obj.caracteristicas, list):
            for item in obj.caracteristicas:
                if item.get('clave') == 'Marca':
                    return item.get('valor', '')
        return ''

    def get_modelo(self, obj):
        if isinstance(obj.caracteristicas, list):
            for item in obj.caracteristicas:
                if item.get('clave') == 'Modelo':
                    return item.get('valor', '')
        return ''

    class Meta:
        model = Productos
        fields = [
            'id', 'nombre', 'descripcion_corta', 'precio', 'stock',
            'disponible', 'tipo_catalogo', 'nombre_categoria',
            'imagen_portada', 'nombre_proveedor', 'proveedor_id', 'rating', 'num_calificaciones',
            'marca', 'modelo', 'proveedor_validado', 'documentacion_registrada', 'ventas_totales'
        ]

class SerializerDetalleProducto(serializers.ModelSerializer):
    imagen_producto = SerializerCatalogoProductoImagen(many=True, read_only=True)
    nombre_proveedor = serializers.CharField(source='proveedor.nombre_empresa', read_only=True)
    proveedor_id = serializers.ReadOnlyField(source='proveedor.id')
    nombre_categoria = serializers.CharField(source='categorias.nombre', read_only=True)
    num_calificaciones = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()
    ventas_totales = serializers.SerializerMethodField()

    def get_ventas_totales(self, obj):
        resultado = (
            Detalles_Venta.objects.filter(producto=obj.id, venta__estado_pago='Pagado')
            .exclude(estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto'])
            .aggregate(total=Sum('cantidad'))
        )
        return resultado['total'] or 0

    def get_num_calificaciones(self, obj):
        from .models import ExperienciaCalificacion
        return ExperienciaCalificacion.objects.filter(
            detalle_venta__producto=obj.id,
            detalle_venta__venta__estado_pago='Pagado',
        ).count()

    def get_rating(self, obj):
        return obj.rating

    class Meta:
        model = Productos
        fields = [
            'id', 'nombre', 'sku', 'caracteristicas', 'precio', 'stock',
            'disponible', 'tipo_catalogo', 'nombre_categoria',
            'imagen_producto', 'nombre_proveedor', 'proveedor_id', 'rating', 'num_calificaciones', 'ventas_totales'
        ]

class FavoritoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Favoritos
        fields = ['id', 'usuario', 'producto', 'paquetes']
        extra_kwargs = {
            'usuario': {'read_only': True},
            'producto': {'required': False, 'allow_null': True},
            'paquetes': {'required': False, 'allow_null': True}
        }


class FavoritoDetailSerializer(serializers.ModelSerializer):
    tipo = serializers.SerializerMethodField()
    item_id = serializers.SerializerMethodField()
    nombre = serializers.SerializerMethodField()
    descripcion = serializers.SerializerMethodField()
    precio = serializers.SerializerMethodField()
    imagen_portada = serializers.SerializerMethodField()
    badge = serializers.SerializerMethodField()
    subtitulo = serializers.SerializerMethodField()

    def get_tipo(self, obj):
        return 'producto' if obj.producto_id else 'paquete'

    def get_item_id(self, obj):
        if obj.producto_id:
            return obj.producto_id
        return obj.paquetes_id

    def get_nombre(self, obj):
        try:
            if obj.producto:
                return obj.producto.nombre
            if obj.paquetes:
                return obj.paquetes.nombre
        except Exception:
            pass
        return ''

    def get_descripcion(self, obj):
        try:
            if obj.producto:
                # Productos no tiene campo 'descripcion', usa caracteristicas
                caract = obj.producto.caracteristicas or {}
                if isinstance(caract, dict):
                    return ', '.join(f"{k}: {v}" for k, v in list(caract.items())[:2])
                
                if isinstance(caract, list):
                    # Formato esperado: [{"clave": "Marca", "valor": "Nike"}, ...]
                    partes = []
                    for c in caract[:2]:
                        if isinstance(c, dict) and 'clave' in c and 'valor' in c:
                            partes.append(f"{c['clave']}: {c['valor']}")
                    return ', '.join(partes)

                return str(caract)[:120]
            if obj.paquetes:
                texto = obj.paquetes.descripcion or ''
                # Eliminamos etiquetas HTML si existen para evitar mostrar código en la tarjeta
                import re
                texto_plano = re.sub(r'<[^>]+>', '', texto)
                return texto_plano[:120] + ('...' if len(texto_plano) > 120 else '')
        except Exception:
            pass
        return ''

    def get_precio(self, obj):
        try:
            if obj.producto:
                return str(obj.producto.precio)
            if obj.paquetes:
                return str(obj.paquetes.precio)
        except Exception:
            pass
        return '0'

    def get_imagen_portada(self, obj):
        try:
            if obj.producto:
                img = obj.producto.imagen_producto.filter(es_portada=True).first()
                if not img:
                    img = obj.producto.imagen_producto.first()
                return img.imagen.url if img and img.imagen else None
            if obj.paquetes:
                img = obj.paquetes.imagen_paquete.filter(es_portada=True).first()
                if not img:
                    img = obj.paquetes.imagen_paquete.first()
                return img.imagen.url if img and img.imagen else None
        except Exception:
            pass
        return None

    def get_badge(self, obj):
        try:
            if obj.producto:
                return obj.producto.get_tipo_catalogo_display() or 'Producto'
            if obj.paquetes and obj.paquetes.categoria_paquete:
                return obj.paquetes.categoria_paquete.nombre
        except Exception:
            pass
        return 'Paquete'

    def get_subtitulo(self, obj):
        try:
            if obj.producto and obj.producto.categorias:
                return obj.producto.categorias.nombre
            if obj.paquetes:
                duracion = obj.paquetes.duracion or ''
                ubicacion = obj.paquetes.ubicacion or ''
                return f"{duracion} · {ubicacion}".strip(' ·')
        except Exception:
            pass
        return ''

    class Meta:
        model = Favoritos
        fields = [
            'id', 'tipo', 'item_id', 'nombre', 'descripcion',
            'precio', 'imagen_portada', 'badge', 'subtitulo'
        ]


class CarritoItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Items
        fields = ['id', 'carrito', 'producto', 'paquetes', 'precio', 'fecha_reserva', 'cantidad']
        extra_kwargs = {
            'carrito': {'read_only': True},
            'producto': {'required': False, 'allow_null': True},
            'paquetes': {'required': False, 'allow_null': True},
            'fecha_reserva': {'required': False, 'allow_null': True},
            'cantidad': {'required': False},
        }

class CarritoItemDetailSerializer(serializers.ModelSerializer):
    tipo = serializers.SerializerMethodField()
    item_id = serializers.SerializerMethodField()
    nombre = serializers.SerializerMethodField()
    precio = serializers.SerializerMethodField()
    imagen = serializers.SerializerMethodField()
    subtitulo = serializers.SerializerMethodField()

    def get_tipo(self, obj):
        return 'paquete' if obj.paquetes_id else 'producto'

    def get_item_id(self, obj):
        return obj.paquetes_id if obj.paquetes_id else obj.producto_id

    def get_nombre(self, obj):
        if obj.paquetes: return obj.paquetes.nombre
        if obj.producto: return obj.producto.nombre
        return ''

    def get_precio(self, obj):
        return str(obj.precio)

    def get_imagen(self, obj):
        try:
            if obj.paquetes:
                img = obj.paquetes.imagen_paquete.filter(es_portada=True).first() or obj.paquetes.imagen_paquete.first()
                return img.imagen.url if img and img.imagen else None
            if obj.producto:
                img = obj.producto.imagen_producto.filter(es_portada=True).first() or obj.producto.imagen_producto.first()
                return img.imagen.url if img and img.imagen else None
        except: pass
        return None

    def get_subtitulo(self, obj):
        if obj.paquetes: return obj.paquetes.ubicacion
        if obj.producto: return obj.producto.categorias.nombre if obj.producto.categorias else ''
        return ''

    # Campos adicionales para paquetes (ayuda al frontend en el carrito)
    tipo_paquete = serializers.SerializerMethodField()
    fecha_realizacion = serializers.SerializerMethodField()

    def get_tipo_paquete(self, obj):
        if obj.paquetes: return obj.paquetes.tipo_paquete
        return None

    def get_fecha_realizacion(self, obj):
        if obj.paquetes: return obj.paquetes.fecha_realizacion
        return None

    stock = serializers.SerializerMethodField()
    disponible = serializers.SerializerMethodField()

    def get_stock(self, obj):
        if obj.paquetes:
            fecha_ref = obj.fecha_reserva or obj.paquetes.fecha_realizacion
            return calcular_cupos_disponibles(obj.paquetes, fecha_ref)
        if obj.producto:
            return obj.producto.stock
        return 0

    def get_disponible(self, obj):
        if obj.paquetes:
            if not obj.paquetes.activo:
                return False
            if obj.paquetes.tipo_paquete == 'fijo' and obj.paquetes.fecha_realizacion:
                return obj.paquetes.fecha_realizacion >= timezone.localdate()
            return True
        if obj.producto:
            return bool(obj.producto.disponible)
        return False

    class Meta:
        model = Items
        fields = [
            'id', 'tipo', 'item_id', 'nombre', 'precio', 'imagen', 'subtitulo',
            'fecha_reserva', 'tipo_paquete', 'fecha_realizacion', 'stock', 'disponible', 'cantidad'
        ]


class SerializerDetalleTour(serializers.ModelSerializer):
    imagen_paquete = SerializersImages(many=True, read_only=True)
    nombre_agencia = serializers.CharField(source='agencia.nombre_agencia', read_only=True)
    agencia_id = serializers.ReadOnlyField(source='agencia.id')
    categoria_paquete_nombre = serializers.CharField(source='categoria_paquete.nombre', read_only=True)
    actividades_detalle = SerializersActividades(source='actividades', many=True, read_only=True)
    reservas_totales = serializers.SerializerMethodField()
    cupos_disponibles = serializers.SerializerMethodField()

    def get_reservas_totales(self, obj):
        resultado = (
            Detalles_Venta.objects.filter(paquete=obj.id, venta__estado_pago='Pagado')
            .exclude(estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'])
            .aggregate(total=Sum('cantidad'))
        )
        return resultado['total'] or 0

    def get_cupos_disponibles(self, obj):
        return calcular_cupos_disponibles(obj)

    class Meta:
        model = PaqueteTuristico
        fields = [
            'id', 'activo', 'nombre', 'descripcion', 'precio', 'duracion', 
            'ubicacion', 'latitud', 'longitud', 'capacidad', 
            'itinerario', 'incluido', 'rating',
            'imagen_paquete', 'nombre_agencia', 'agencia_id', 'categoria_paquete_nombre',
            'actividades_detalle', 'reservas_totales',
            'fecha_realizacion', 'tipo_paquete', 'cupos_disponibles',
            'modalidades_turismo', 'clasificacion_actividades',
            'requisitos_participantes', 'condiciones_operacion',
            'medidas_seguridad', 'informacion_sostenibilidad'
        ]


# ─── Serializers de Perfil de Usuario ─────────────────────────────────────────

class AgenciaPerfilSerializer(serializers.ModelSerializer):
    """
    Lectura y actualización parcial del perfil de una Agencia.
    - nit, rut      → inmutables una vez registrados.
    - rnt           → editable solo tras 30 días desde su registro.
    - foto_url      → URL pública del logotipo en Cloudinary.
    - logotipo      → excluido de edición directa (se actualiza vía /perfil/foto/).
    """
    foto_url = serializers.SerializerMethodField()
    foto_portada_url = serializers.SerializerMethodField()
    documentacion_registrada = serializers.SerializerMethodField()

    def get_foto_url(self, obj):
        if obj.logotipo:
            return obj.logotipo.url
        return None

    def get_foto_portada_url(self, obj):
        if obj.foto_portada:
            return obj.foto_portada.url
        return None

    def get_documentacion_registrada(self, obj):
        return bool(
            (obj.nit or '').strip()
            or (obj.rut or '').strip()
            or (obj.rnt or '').strip()
        )

    def validate_nit(self, value):
        normalizado = _normalizar_doc_legal(value)
        if normalizado and not NIT_RUT_REGEX.match(normalizado):
            raise serializers.ValidationError(
                'Ingresa un NIT válido (6 a 12 dígitos, con dígito de verificación opcional separado por guion).'
            )
        return normalizado

    def validate_rut(self, value):
        normalizado = _normalizar_doc_legal(value)
        if normalizado and not NIT_RUT_REGEX.match(normalizado):
            raise serializers.ValidationError(
                'Ingresa un RUT válido (6 a 12 dígitos, con dígito de verificación opcional separado por guion).'
            )
        return normalizado

    def validate_rnt(self, value):
        normalizado = _normalizar_doc_legal(value)
        if normalizado and not RNT_REGEX.match(normalizado):
            raise serializers.ValidationError(
                'Ingresa un RNT válido (4 a 10 dígitos numéricos).'
            )
        return normalizado

    def validate(self, attrs):
        instance = self.instance
        if instance:
            # --- Regla: NIT y RUT son inmutables después de ser registrados ---
            for field in ['nit', 'rut']:
                if field in attrs:
                    current_val = _normalizar_doc_legal(getattr(instance, field))
                    new_val = attrs[field]
                    if current_val and new_val is None:
                        raise serializers.ValidationError({
                            field: f"El {field.upper()} ya está registrado y no puede eliminarse ni modificarse."
                        })
                    if current_val and current_val != new_val:
                        raise serializers.ValidationError({
                            field: f"El {field.upper()} ya está registrado y no puede modificarse."
                        })

            # --- Regla para RNT: Inmutable durante 30 días ---
            if 'rnt' in attrs:
                current_rnt = _normalizar_doc_legal(getattr(instance, 'rnt'))
                nueva_rnt = attrs['rnt']

                if current_rnt and nueva_rnt is None:
                    raise serializers.ValidationError({
                        "rnt": "El RNT ya está registrado y no puede eliminarse."
                    })
                if current_rnt and current_rnt != nueva_rnt:
                    ahora = timezone.now()
                    referencia = instance.rnt_registrado_at or instance.date_joined
                    limite_edicion = referencia + timedelta(days=30)

                    if ahora <= limite_edicion:
                        delta = limite_edicion - ahora
                        dias = delta.days
                        horas = delta.seconds // 3600
                        raise serializers.ValidationError({
                            "rnt": f"El RNT ya está registrado. Faltan {dias} días y {horas} horas para la próxima renovación obligatoria."
                        })
                    else:
                        attrs['rnt_registrado_at'] = ahora
                elif not current_rnt and nueva_rnt:
                    attrs['rnt_registrado_at'] = timezone.now()
        return attrs

    class Meta:
        model = Agencia
        fields = [
            'id', 'username', 'email', 'email_verificado', 'first_name', 'last_name',
            'nombre_agencia', 'numero_telefonico', 'descripcion',
            'informacion_contacto', 'horario_atencion',
            'nit', 'rnt', 'rut', 'rnt_registrado_at',
            'documentos_verificados_admin', 'documentacion_registrada',
            'foto_url', 'foto_portada_url', 'date_joined',
        ]
        read_only_fields = [
            'id', 'email', 'email_verificado', 'username',
            'documentos_verificados_admin', 'rnt_registrado_at',
            'foto_url', 'foto_portada_url', 'date_joined',
        ]


class ProveedorPerfilSerializer(serializers.ModelSerializer):
    """
    Lectura y actualización parcial del perfil de un Proveedor.
    - nit, rut  → inmutables una vez registrados.
    - foto_url  → URL pública de la foto de perfil en Cloudinary.
    """
    foto_url = serializers.SerializerMethodField()
    foto_portada_url = serializers.SerializerMethodField()
    documentacion_registrada = serializers.SerializerMethodField()

    def get_foto_url(self, obj):
        if obj.foto_perfil:
            return obj.foto_perfil.url
        return None

    def get_foto_portada_url(self, obj):
        if obj.foto_portada:
            return obj.foto_portada.url
        return None

    def get_documentacion_registrada(self, obj):
        return bool((obj.nit or '').strip() or (obj.rut or '').strip())

    def validate_nit(self, value):
        normalizado = _normalizar_doc_legal(value)
        if normalizado and not NIT_RUT_REGEX.match(normalizado):
            raise serializers.ValidationError(
                'Ingresa un NIT válido (6 a 12 dígitos, con dígito de verificación opcional separado por guion).'
            )
        return normalizado

    def validate_rut(self, value):
        normalizado = _normalizar_doc_legal(value)
        if normalizado and not NIT_RUT_REGEX.match(normalizado):
            raise serializers.ValidationError(
                'Ingresa un RUT válido (6 a 12 dígitos, con dígito de verificación opcional separado por guion).'
            )
        return normalizado

    def validate(self, attrs):
        instance = self.instance
        if instance:
            # NIT y RUT inmutables después de ser registrados
            for field in ['nit', 'rut']:
                if field in attrs:
                    current_val = _normalizar_doc_legal(getattr(instance, field))
                    new_val = attrs[field]
                    if current_val and new_val is None:
                        raise serializers.ValidationError({
                            field: f"El {field.upper()} ya está registrado y no puede eliminarse ni modificarse."
                        })
                    if current_val and current_val != new_val:
                        raise serializers.ValidationError({
                            field: f"El {field.upper()} ya está registrado y es inmutable para este perfil."
                        })
        return attrs

    class Meta:
        model = Proveedor
        fields = [
            'id', 'username', 'email', 'email_verificado', 'first_name', 'last_name',
            'nombre_empresa', 'numero_telefonico', 'descripcion',
            'informacion_contacto', 'horario_atencion',
            'nit', 'rut',
            'documentos_verificados_admin', 'documentacion_registrada',
            'foto_url', 'foto_portada_url'
        ]
        read_only_fields = [
            'id', 'email', 'email_verificado', 'username',
            'documentos_verificados_admin', 'foto_url', 'foto_portada_url',
        ]


class TuristaPerfilSerializer(serializers.ModelSerializer):
    """
    Lectura y actualización parcial del perfil de un Turista.
    - numero_identidad → read_only (dato legal inmutable).
    - foto_url         → URL pública de la foto de perfil en Cloudinary.
    """
    foto_url = serializers.SerializerMethodField()
    foto_portada_url = serializers.SerializerMethodField()

    def get_foto_url(self, obj):
        if obj.foto_perfil:
            return obj.foto_perfil.url
        return None

    def get_foto_portada_url(self, obj):
        if obj.foto_portada:
            return obj.foto_portada.url
        return None

    def validate(self, attrs):
        instance = self.instance
        if instance:
            field = 'numero_identidad'
            if field in attrs:
                current_val = getattr(instance, field)
                if current_val and current_val != attrs[field]:
                    raise serializers.ValidationError({
                        field: "El número de identidad ya está registrado y no puede modificarse."
                    })
        return attrs

    class Meta:
        model = Turista
        fields = [
            'id', 'username', 'email', 'email_verificado', 'first_name', 'last_name',
            'fecha_nacimiento', 'numero_identidad', 'numero_telefonico',
            'foto_url', 'foto_portada_url',
        ]
        read_only_fields = ['id', 'email', 'email_verificado', 'username', 'foto_url', 'foto_portada_url']

class ExperienciaEvidenciaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    def get_url(self, obj):
        if obj.imagen:
            return obj.imagen.url
        return None

    class Meta:
        model = ExperienciaEvidencia
        fields = ['id', 'detalle_venta', 'url', 'fecha_subida']

class ExperienciaCalificacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExperienciaCalificacion
        fields = ['id', 'detalle_venta', 'puntuacion', 'comentario', 'fecha']

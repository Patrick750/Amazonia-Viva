from rest_framework import serializers
from decimal import Decimal
from .models import Productos, ProductoImagen, Proveedor, Detalles_Venta
from .uploads import validar_archivo_imagen
from django.db.models import Sum

class ProductoImagenSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    
    def get_url(self, obj):
        if obj.imagen:
            return obj.imagen.url
        return None

    class Meta:
        model = ProductoImagen
        fields = ['id', 'url', 'es_portada']

class ProductoSerializer(serializers.ModelSerializer):
    imagen_producto = ProductoImagenSerializer(many=True, read_only=True)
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
    proveedor = serializers.PrimaryKeyRelatedField(read_only=True)
    nombre_categoria = serializers.CharField(source='categorias.nombre', read_only=True)
    marca = serializers.SerializerMethodField()
    modelo = serializers.SerializerMethodField()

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

    ventas_totales = serializers.SerializerMethodField()
    num_calificaciones = serializers.SerializerMethodField()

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

    class Meta:
        model = Productos
        extra_kwargs = {'precio': {'min_value': Decimal('0.01')}, 'stock': {'min_value': 0}}
        fields = [
            'id', 'nombre', 'sku', 'caracteristicas', 'stock', 'precio', 
            'disponible', 'categorias', 'proveedor', 'tipo_catalogo', 'rating',
            'imagen_producto', 'archivos_subidos', 'imagenes_eliminar',
            'nombre_categoria', 'marca', 'modelo', 'ventas_totales', 'num_calificaciones'
        ]

    def create(self, validated_data):
        archivos = validated_data.pop('archivos_subidos', [])
        producto = Productos.objects.create(**validated_data)

        if archivos:
            for archivo in archivos:
                ProductoImagen.objects.create(producto=producto, imagen=archivo)

        return producto

    def update(self, instance, validated_data):
        archivos = validated_data.pop('archivos_subidos', [])
        imagenes_eliminar_list = validated_data.pop('imagenes_eliminar', [])
        
        if imagenes_eliminar_list:
            import cloudinary.uploader
            for img_id in imagenes_eliminar_list:
                try:
                    img = ProductoImagen.objects.get(id=img_id, producto=instance)
                    if img.imagen:
                        cloudinary.uploader.destroy(img.imagen.public_id)
                    img.delete()
                except ProductoImagen.DoesNotExist:
                    pass

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if archivos:
            for archivo in archivos:
                ProductoImagen.objects.create(producto=instance, imagen=archivo)
                
        return instance

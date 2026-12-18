from django.contrib import admin

from .models import (
    Agencia,
    EstandarPaquete,
    FuenteEstandarPaquete,
    ModalidadTurismo,
    PrincipioEstandarPaquete,
    Proveedor,
    Turista,
    Usuario,
)


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ('email', 'username', 'is_active', 'email_verificado', 'terminos_aceptados_en', 'is_staff')
    list_filter = ('email_verificado', 'is_active', 'is_staff')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    readonly_fields = ('email_verificado_en', 'verificacion_enviada_en', 'terminos_aceptados_en')


@admin.register(Agencia)
class AgenciaAdmin(admin.ModelAdmin):
    list_display = ('nombre_agencia', 'email', 'nit', 'rnt', 'rut', 'documentos_verificados_admin', 'email_verificado')
    list_filter = ('documentos_verificados_admin', 'email_verificado', 'is_active')
    list_editable = ('documentos_verificados_admin',)
    search_fields = ('nombre_agencia', 'email', 'nit', 'rnt', 'rut')
    readonly_fields = ('email_verificado_en', 'verificacion_enviada_en', 'terminos_aceptados_en', 'rnt_registrado_at')


@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ('nombre_empresa', 'email', 'nit', 'rut', 'documentos_verificados_admin', 'email_verificado')
    list_filter = ('documentos_verificados_admin', 'email_verificado', 'is_active')
    list_editable = ('documentos_verificados_admin',)
    search_fields = ('nombre_empresa', 'email', 'nit', 'rut')
    readonly_fields = ('email_verificado_en', 'verificacion_enviada_en', 'terminos_aceptados_en')


@admin.register(Turista)
class TuristaAdmin(admin.ModelAdmin):
    list_display = ('email', 'username', 'numero_identidad', 'email_verificado', 'terminos_aceptados_en')
    list_filter = ('email_verificado', 'is_active')
    search_fields = ('email', 'username', 'numero_identidad', 'first_name', 'last_name')
    readonly_fields = ('email_verificado_en', 'verificacion_enviada_en', 'terminos_aceptados_en')


admin.site.register(EstandarPaquete)
admin.site.register(ModalidadTurismo)
admin.site.register(PrincipioEstandarPaquete)
admin.site.register(FuenteEstandarPaquete)

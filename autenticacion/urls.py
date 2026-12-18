from django.urls import path
from . import views, vistas_reportes, vistas_liquidacion
from .views import (
    RegistroAgencia, RegistroProveedor, VerificarEmail, RegistroTurista,
    ConfirmarVerificacionEmailView, ReenviarVerificacionEmailView,
    SolicitarRecuperacionPasswordView, ConfirmarRecuperacionPasswordView,
    Login, Logout, RefreshTokenView, Actividades, NewPack, UpdatePack, PaquetesTuristicos, 
    DeletePack, CatalogoTours, CatalogoProductos, CategoriaPaqueteListView,
    CategoriaProductoListView, FavoritoView, CarritoView, DetalleTourPublico,
    DetalleProductoPublico, UserStatsView, PerfilView, PerfilFotoView,
    ConfigLegalView, ConfirmarPasswordView, PerfilPublicoView, ProcesarPagoView,
    CuposDisponiblesView, MisReservasView, CancelarReservaView, DashboardKPIsView,
    CargaMasivaPaquetesAPIView, EstandarPaquetesView
)
from .vistas_pagos import WompiWebhookView, EstadoPedidoView, CancelarPedidoPendienteView, PedidoPendienteActivoView
from .views_productos import ProductosAPIView, ProductoDetalleAPIView, CargaMasivaProductosAPIView
from .vistas_experiencias import (
    ExperienciasDashboardView, SubirEvidenciaView, DetalleFeedbackView,
    MisExperienciasTuristaView, DescargarEvidenciasZipView
)
from .vistas_recorridos import (
    RecorridosAgenciaView, PuntosRecorridoView, FinalizarRecorridoView, PublicarRecorridoView, EliminarRecorridoView,
    RecorridoPublicoView, RecorridosHabilitadosTuristaView, RecorridoTuristaView, GrupoRecorridoView,
    PerfilViajeroGrupoView
)

urlpatterns = [
    path('venta/pendiente/', PedidoPendienteActivoView.as_view(), name='pedido_pendiente_activo'),
    path('venta/<int:pk>/cancelar/', CancelarPedidoPendienteView.as_view(), name='cancelar_pedido_pendiente'),
    path('pagos/wompi/webhook/', WompiWebhookView.as_view(), name='wompi_webhook'),
    path('venta/<int:pk>/estado/', EstadoPedidoView.as_view(), name='estado_pedido'),
    path('token/refresh/', RefreshTokenView.as_view(), name='token_refresh'),
    path("turista/experiencias/", MisExperienciasTuristaView.as_view(), name='mis_experiencias_turista'),
    path('signup/agencia/', RegistroAgencia.as_view(), name='signup_agencia'),
    path('signup/proveedor/', RegistroProveedor.as_view(), name='signup_proveedor'),
    path('signup/turista/', RegistroTurista.as_view(), name='signup_turista'),
    path('verificaremail/', VerificarEmail.as_view(), name='verificar_email'),
    path('auth/verificar-email/', ConfirmarVerificacionEmailView.as_view(), name='auth_verificar_email'),
    path('auth/reenviar-verificacion/', ReenviarVerificacionEmailView.as_view(), name='auth_reenviar_verificacion'),
    path('auth/password-reset/', SolicitarRecuperacionPasswordView.as_view(), name='auth_password_reset'),
    path('auth/password-reset/confirm/', ConfirmarRecuperacionPasswordView.as_view(), name='auth_password_reset_confirm'),
    path('login/', Login.as_view(), name='auth_login'),
    path("logout/", Logout.as_view(), name="logout"),
    path("config/legal/", ConfigLegalView.as_view(), name="config_legal"),
    path("actividades/", Actividades.as_view(), name="actividades"),
    path("estandar-paquetes/", EstandarPaquetesView.as_view(), name="estandar_paquetes"),
    path("createnewpack/", NewPack.as_view(), name="createnewpack"),
    path("updatepack/<int:pk>/", UpdatePack.as_view(), name="updatepack"),
    path("deletepack/<int:pk>/", DeletePack.as_view(), name="deletepack"),
    path("pack/", PaquetesTuristicos.as_view(), name="packs"),
    path("pack/carga-masiva/", CargaMasivaPaquetesAPIView.as_view(), name="paquetes_carga_masiva"),
    path("productos/", ProductosAPIView.as_view(), name="productos_list_create"),
    path("productos/carga-masiva/", CargaMasivaProductosAPIView.as_view(), name="productos_carga_masiva"),
    path("productos/<int:pk>/", ProductoDetalleAPIView.as_view(), name="productos_detail"),
    path("catalogo/tours/", CatalogoTours.as_view(), name="catalogo_tours"),
    path("catalogo/productos/", CatalogoProductos.as_view(), name="catalogo_productos"),
    path("categorias-paquetes/", CategoriaPaqueteListView.as_view(), name="categorias_paquetes"),
    path("categorias-productos/", CategoriaProductoListView.as_view(), name="categorias_productos"),
    path("favoritos/", FavoritoView.as_view(), name="favoritos"),
    path("favoritos/<int:pk>/", FavoritoView.as_view(), name="favorito_detail"),
    path("carrito/", CarritoView.as_view(), name="carrito"),
    path("carrito/<int:pk>/", CarritoView.as_view(), name="carrito_detail"),

    path("catalogo/tours/<int:pk>/", DetalleTourPublico.as_view(), name="detalle_tour_publico"),
    path("catalogo/productos/<int:pk>/", DetalleProductoPublico.as_view(), name="detalle_producto_publico"),
    path("user/stats/", UserStatsView.as_view(), name="user_stats"),
    path("dashboard/stats/", DashboardKPIsView.as_view(), name="dashboard_stats"),
    path("perfil/", PerfilView.as_view(), name="perfil_usuario"),
    path("perfil/foto/", PerfilFotoView.as_view(), name="perfil_foto"),
    path("perfil/publico/<int:id>/", PerfilPublicoView.as_view(), name="perfil_publico_api"),
    path("confirmar-password/", ConfirmarPasswordView.as_view(), name="confirmar_password"),
    path("venta/procesar/", ProcesarPagoView.as_view(), name="procesar_pago"),
    path("cupos/<int:pk>/", CuposDisponiblesView.as_view(), name="cupos_disponibles"),
    path("mis-reservas/", MisReservasView.as_view(), name="mis_reservas"),
    path("mis-reservas/<int:pk>/cancelar/", CancelarReservaView.as_view(), name='cancelar_reserva'),
    path("mis-productos/", views.MisProductosTuristaView.as_view(), name='mis_productos_turista'),
    path("mis-productos/devolucion/", views.SolicitarDevolucionAPIView.as_view(), name='solicitar_devolucion'),
    path("mis-productos/cancelar/", views.CancelarPedidoTuristaAPIView.as_view(), name='cancelar_pedido_turista'),
    # --- GESTIÓN LOGÍSTICA (AGENCIAS) ---
    path("agencia/gestion-logistica/", views.GestionLogisticaAgenciaAPIView.as_view(), name='gestion_agencia_logistica'),
    path("agencia/gestion-logistica/anular/", views.GestionAnularReservaAgenciaAPIView.as_view(), name='gestion_agencia_anular'),
    path("agencia/gestion-logistica/anular-salida/", views.GestionAnularSalidaAgenciaAPIView.as_view(), name='gestion_agencia_anular_salida'),
    path("agencia/gestion-logistica/exportar/", vistas_reportes.ExportarManifiestoAgenciaAPIView.as_view(), name='exportar_manifiesto_agencia'),

    # --- GESTIÓN LOGÍSTICA (PROVEEDORES) ---
    path("proveedor/gestion-logistica/", views.GestionLogisticaProveedorAPIView.as_view(), name='gestion_proveedor_logistica'),
    path("proveedor/gestion-logistica/anular/", views.GestionAnularReservaProveedorAPIView.as_view(), name='gestion_proveedor_anular'),
    path("proveedor/gestion-logistica/actualizar-estado/", views.GestionActualizarEstadoPedidoAPIView.as_view(), name='gestion_proveedor_actualizar_estado'),
    path("proveedor/gestion-logistica/exportar/", vistas_reportes.ExportarDespachoProveedorAPIView.as_view(), name='exportar_despacho_proveedor'),
    path("proveedor/gestion-logistica/exportar-global/", vistas_reportes.ExportarVentasGlobalesMensualAPIView.as_view(), name='exportar_ventas_globales_mensual'),

    # Endpoints de Experiencias y Feedback
    path("experiencias/dashboard/", ExperienciasDashboardView.as_view(), name='experiencias_dashboard'),
    path("experiencias/<int:pk>/evidencia/", SubirEvidenciaView.as_view(), name='subir_evidencia'),
    path("experiencias/<int:pk>/feedback/", DetalleFeedbackView.as_view(), name='detalle_feedback'),
    path("experiencias/<int:pk>/zip/", DescargarEvidenciasZipView.as_view(), name='descargar_evidencias_zip'),

    # ── Recorridos GPS (MEJ-001) ──────────────────────────────────────────────
    path("recorridos/", RecorridosAgenciaView.as_view(), name='recorridos_agencia'),
    path("recorridos/<uuid:id_cliente>/", EliminarRecorridoView.as_view(), name='recorrido_eliminar'),
    path("recorridos/<uuid:id_cliente>/puntos/", PuntosRecorridoView.as_view(), name='recorrido_puntos'),
    path("recorridos/<uuid:id_cliente>/finalizar/", FinalizarRecorridoView.as_view(), name='recorrido_finalizar'),
    path("recorridos/<uuid:id_cliente>/publicar/", PublicarRecorridoView.as_view(), name='recorrido_publicar'),
    path("paquetes/<int:pk>/recorrido/", RecorridoPublicoView.as_view(), name='recorrido_publico'),
    path("turista/recorridos-habilitados/", RecorridosHabilitadosTuristaView.as_view(), name='recorridos_habilitados'),
    path("turista/paquetes/<int:pk>/recorrido/", RecorridoTuristaView.as_view(), name='recorrido_turista'),
    path("turista/paquetes/<int:pk>/grupo/", GrupoRecorridoView.as_view(), name='recorrido_grupo'),
    path("turista/grupo/viajeros/<int:usuario_id>/", PerfilViajeroGrupoView.as_view(), name='perfil_viajero_grupo'),

    # ── Módulo Liquidación / Billetera Virtual ────────────────────────────────
    path("liquidacion/saldos/", vistas_liquidacion.LiquidacionSaldosView.as_view(), name='liquidacion_saldos'),
    path("liquidacion/solicitar-retiro/", vistas_liquidacion.SolicitarRetiroView.as_view(), name='liquidacion_retiro'),
    path("liquidacion/retiros/", vistas_liquidacion.RetirosView.as_view(), name='liquidacion_retiros'),
    path("liquidacion/movimientos/", vistas_liquidacion.MovimientosView.as_view(), name='liquidacion_movimientos'),
    path("liquidacion/exportar/", vistas_liquidacion.ExportarMovimientosView.as_view(), name='liquidacion_exportar'),
]

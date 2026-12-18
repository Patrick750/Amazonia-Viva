"""
URL configuration for amazoniaviva project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.http import HttpResponse
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from autenticacion.throttles import AdminLoginThrottle


def admin_login_throttled(request, *args, **kwargs):
    if request.method == 'POST' and not AdminLoginThrottle().allow_request(request, None):
        return HttpResponse('Demasiados intentos. Intente nuevamente en un minuto.', status=429)
    return admin.site.login(request, *args, **kwargs)


urlpatterns = [
    path('admin/login/', admin_login_throttled),
    path('admin/', admin.site.urls),
    path('api/', include('autenticacion.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]

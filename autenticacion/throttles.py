import hashlib
import ipaddress
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.throttling import BaseThrottle
from .models import IntentosCredenciales

_TRUSTED_PROXY_NETWORKS = (
    ipaddress.ip_network('127.0.0.0/8'),
    ipaddress.ip_network('10.0.0.0/8'),
    ipaddress.ip_network('172.16.0.0/12'),
    ipaddress.ip_network('192.168.0.0/16'),
    ipaddress.ip_network('169.254.0.0/16'),
    ipaddress.ip_network('::1/128'),
    ipaddress.ip_network('fc00::/7'),
    ipaddress.ip_network('fe80::/10'),
)


def _is_trusted_proxy_ip(ip):
    return any(ip in net for net in _TRUSTED_PROXY_NETWORKS)


class CredentialsThrottle(BaseThrottle):
    """Contador compartido entre workers, serializado en la base de datos."""
    scope_prefix = ''
    max_attempts = 5

    def allow_request(self, request, view):
        identities = ['ip:' + self.get_ident(request)]
        user = getattr(request, 'user', None)
        if getattr(user, 'is_authenticated', False):
            identities.append('user:' + str(user.pk))
        else:
            req_data = getattr(request, 'data', None)
            if isinstance(req_data, dict) and req_data.get('email'):
                identities.append('email:' + str(req_data['email']).strip().lower())
            elif not hasattr(request, 'data') and hasattr(request, 'POST') and request.POST.get('username'):
                identities.append('username:' + str(request.POST['username']).strip().lower())
        allowed = True
        for identity in identities:
            key = hashlib.sha256(f'{self.scope_prefix}{identity}'.encode()).hexdigest()
            with transaction.atomic():
                IntentosCredenciales.objects.get_or_create(clave=key)
                bucket = IntentosCredenciales.objects.select_for_update().get(clave=key)
                now = timezone.now()
                if bucket.inicio <= now - timedelta(minutes=1):
                    bucket.inicio, bucket.intentos = now, 0
                if bucket.intentos >= self.max_attempts:
                    allowed = False
                else:
                    bucket.intentos += 1
                bucket.save(update_fields=['inicio', 'intentos'])
        return allowed

    @staticmethod
    def _parse_ip(raw):
        ip = ipaddress.ip_address(raw)
        if getattr(ip, 'ipv4_mapped', None) is not None:
            ip = ip.ipv4_mapped
        return ip

    def get_ident(self, request):
        remote_addr = (request.META.get('REMOTE_ADDR') or '').strip()
        if not remote_addr:
            return 'unknown'
        try:
            remote_ip = self._parse_ip(remote_addr)
        except ValueError:
            return remote_addr

        trusted_proxies = max(0, int(getattr(settings, 'TRUSTED_PROXY_COUNT', 0) or 0))
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if isinstance(xff, str) and xff and trusted_proxies > 0 and _is_trusted_proxy_ip(remote_ip):
            candidates = [part.strip() for part in xff.split(',') if part.strip()]
            if len(candidates) >= trusted_proxies:
                try:
                    trusted_hops = [str(self._parse_ip(hop)) for hop in candidates[-trusted_proxies:]]
                    return trusted_hops[0]
                except ValueError:
                    pass
        return str(remote_ip)

    def wait(self):
        return 60


class AuthEmailThrottle(CredentialsThrottle):
    """Límite aislado para verificación y recuperación de contraseña por correo."""
    scope_prefix = 'auth_email:'
    max_attempts = 5


class RegistroThrottle(CredentialsThrottle):
    """Límite aislado para registro de cuentas."""
    scope_prefix = 'registro:'
    max_attempts = 10


class TokenRefreshThrottle(CredentialsThrottle):
    """Límite aislado para renovación de tokens JWT."""
    scope_prefix = 'token_refresh:'
    max_attempts = 30


class AdminLoginThrottle(CredentialsThrottle):
    """Límite aislado para POST /admin/login/."""
    scope_prefix = 'admin_login:'
    max_attempts = 5


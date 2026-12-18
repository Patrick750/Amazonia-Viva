import logging
from datetime import timedelta
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger('autenticacion')

EMAIL_VERIFICATION_SALT = 'autenticacion.email_verification.v1'
REENVIO_COOLDOWN_SEGUNDOS = 60


def generar_token_verificacion(usuario) -> str:
    return signing.dumps(
        {'uid': usuario.pk, 'email': usuario.email.strip().lower()},
        salt=EMAIL_VERIFICATION_SALT,
    )


def validar_token_verificacion(token: str) -> dict:
    max_age = getattr(settings, 'EMAIL_VERIFICATION_TIMEOUT', 86400)
    return signing.loads(
        token,
        salt=EMAIL_VERIFICATION_SALT,
        max_age=max_age,
    )


def enviar_correo_verificacion(usuario, force: bool = False) -> bool:
    if usuario.email_verificado:
        return False

    if (
        not force
        and usuario.verificacion_enviada_en
        and (timezone.now() - usuario.verificacion_enviada_en) < timedelta(seconds=REENVIO_COOLDOWN_SEGUNDOS)
    ):
        return False

    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    token = generar_token_verificacion(usuario)
    url = f"{frontend_url}/auth/verificar-email?token={quote(token)}"
    nombre = usuario.first_name or usuario.username or usuario.email

    mensaje = (
        f"Hola {nombre},\n\n"
        "Gracias por registrarte en Amazonia Viva.\n"
        "Para activar tu cuenta y verificar tu correo electrónico, abre el siguiente enlace:\n\n"
        f"{url}\n\n"
        "Este enlace es válido por 24 horas y puede usarse una sola vez.\n"
        "Si no creaste esta cuenta, puedes ignorar este correo.\n"
    )

    try:
        send_mail(
            subject='Verifica tu correo electrónico — Amazonia Viva',
            message=mensaje,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[usuario.email],
            fail_silently=False,
        )
    except Exception:
        logger.exception('No se pudo enviar el correo de verificación al usuario %s', usuario.pk)
        return False

    usuario.verificacion_enviada_en = timezone.now()
    usuario.save(update_fields=['verificacion_enviada_en'])
    return True


def enviar_correo_recuperacion(usuario) -> bool:
    if not usuario.is_active or not usuario.has_usable_password():
        return False

    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    url = f"{frontend_url}/auth/restablecer-password?uid={uid}&token={quote(token)}"
    nombre = usuario.first_name or usuario.username or usuario.email

    mensaje = (
        f"Hola {nombre},\n\n"
        "Recibimos una solicitud para restablecer la contraseña de tu cuenta en Amazonia Viva.\n"
        "Para elegir una nueva contraseña, abre el siguiente enlace:\n\n"
        f"{url}\n\n"
        "Este enlace expirará en 1 hora y solo puede usarse una vez.\n"
        "Si no solicitaste este cambio, puedes ignorar este correo.\n"
    )

    try:
        send_mail(
            subject='Recuperación de contraseña — Amazonia Viva',
            message=mensaje,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[usuario.email],
            fail_silently=False,
        )
    except Exception:
        logger.exception('No se pudo enviar el correo de recuperación al usuario %s', usuario.pk)
        return False

    return True

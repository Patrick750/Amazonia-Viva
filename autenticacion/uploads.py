"""Validadores de seguridad para cargas de imágenes, archivos ZIP y hojas de cálculo."""
import zipfile
from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError

IMAGEN_FORMATOS_PERMITIDOS = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}
PIL_FORMATOS_PERMITIDOS = {'JPEG', 'PNG', 'WEBP', 'GIF'}
MAX_IMAGEN_BYTES = 10 * 1024 * 1024
MAX_IMAGEN_PERFIL_BYTES = 20 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000

MAX_BULK_FILE_BYTES = 5 * 1024 * 1024
MAX_XLSX_ENTRIES = 200
MAX_XLSX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024
MAX_BULK_ROWS = 500
MAX_BULK_COLS = 50
MAX_CELL_CHARS = 2000

_MIME_A_PIL = {
    'image/jpeg': 'JPEG',
    'image/png': 'PNG',
    'image/webp': 'WEBP',
    'image/gif': 'GIF',
}


def _detectar_formato_magic(cabecera):
    if cabecera.startswith(b'\xff\xd8\xff'):
        return 'JPEG'
    if cabecera.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'PNG'
    if cabecera.startswith((b'GIF87a', b'GIF89a')):
        return 'GIF'
    if len(cabecera) >= 12 and cabecera[:4] == b'RIFF' and cabecera[8:12] == b'WEBP':
        return 'WEBP'
    return None


def validar_archivo_imagen(archivo, max_bytes=MAX_IMAGEN_BYTES):
    """Valida tamaño, MIME declarado, magic bytes, dimensiones y decodificación Pillow."""
    if not archivo:
        raise ValidationError('No se proporcionó ningún archivo de imagen.')

    tamano = getattr(archivo, 'size', None)
    if tamano is None or tamano <= 0:
        raise ValidationError('El archivo de imagen está vacío.')
    if tamano > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationError(f'La imagen no puede superar los {max_mb} MB.')

    content_type = (getattr(archivo, 'content_type', '') or '').lower().split(';')[0].strip()
    if content_type not in IMAGEN_FORMATOS_PERMITIDOS:
        raise ValidationError('Solo se permiten imágenes JPG, PNG, WEBP o GIF.')

    try:
        archivo.seek(0)
        cabecera = archivo.read(16)
        archivo.seek(0)
        formato_magic = _detectar_formato_magic(cabecera)
        if not formato_magic:
            raise ValidationError('El contenido del archivo no corresponde a una imagen válida (JPG, PNG, WEBP o GIF).')

        if _MIME_A_PIL.get(content_type) != formato_magic:
            raise ValidationError('El tipo de archivo declarado no coincide con el contenido real de la imagen.')

        try:
            with Image.open(archivo) as img:
                formato_pil = (img.format or '').upper()
                if formato_pil not in PIL_FORMATOS_PERMITIDOS or formato_pil != formato_magic:
                    raise ValidationError('Formato de imagen no permitido o inconsistente.')
                ancho, alto = img.size
                if ancho <= 0 or alto <= 0 or (ancho * alto) > MAX_IMAGE_PIXELS:
                    raise ValidationError('Las dimensiones de la imagen exceden el límite permitido.')
                img.verify()
        except ValidationError:
            raise
        except (Image.DecompressionBombError, UnidentifiedImageError, OSError, SyntaxError, ValueError):
            raise ValidationError('El archivo de imagen está dañado o no es válido.')
    finally:
        try:
            archivo.seek(0)
        except Exception:
            pass

    return archivo


def validar_xlsx_zip_seguro(archivo):
    """Valida que un archivo .xlsx sea un contenedor OOXML seguro y libre de zip-bombs."""
    if not archivo:
        raise ValidationError('No se proporcionó ningún archivo.')

    tamano = getattr(archivo, 'size', None)
    if tamano is None or tamano <= 0:
        raise ValidationError('El archivo está vacío.')
    if tamano > MAX_BULK_FILE_BYTES:
        max_mb = MAX_BULK_FILE_BYTES // (1024 * 1024)
        raise ValidationError(f'El archivo no puede superar los {max_mb} MB.')

    try:
        archivo.seek(0)
        firma = archivo.read(4)
        archivo.seek(0)
        if firma != b'PK\x03\x04':
            raise ValidationError('El archivo .xlsx no es un paquete OOXML válido.')

        try:
            with zipfile.ZipFile(archivo, 'r') as zf:
                infos = zf.infolist()
                if not infos or len(infos) > MAX_XLSX_ENTRIES:
                    raise ValidationError('El archivo .xlsx excede la cantidad máxima de entradas permitidas.')

                nombres = set()
                total_descomprimido = 0
                for info in infos:
                    nombre = info.filename
                    if (
                        not nombre
                        or nombre.startswith('/')
                        or '\\' in nombre
                        or '..' in nombre.split('/')
                    ):
                        raise ValidationError('El archivo .xlsx contiene rutas inválidas.')
                    nombres.add(nombre)

                    if info.file_size > MAX_XLSX_UNCOMPRESSED_BYTES:
                        raise ValidationError('El archivo .xlsx excede el tamaño descomprimido permitido.')

                    with zf.open(info, 'r') as entrada:
                        while True:
                            bloque = entrada.read(65536)
                            if not bloque:
                                break
                            total_descomprimido += len(bloque)
                            if total_descomprimido > MAX_XLSX_UNCOMPRESSED_BYTES:
                                raise ValidationError('El archivo .xlsx excede el límite máximo de descompresión.')

                if '[Content_Types].xml' not in nombres or 'xl/workbook.xml' not in nombres:
                    raise ValidationError('El archivo .xlsx no tiene la estructura mínima requerida.')
        except ValidationError:
            raise
        except (zipfile.BadZipFile, RuntimeError, OSError, ValueError):
            raise ValidationError('El archivo .xlsx está corrupto o no es válido.')
    finally:
        try:
            archivo.seek(0)
        except Exception:
            pass

    return archivo

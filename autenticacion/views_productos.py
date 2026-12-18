from decimal import Decimal, InvalidOperation
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from .permissions import IsProveedor
from django.db import transaction
from django.shortcuts import get_object_or_404
import json
from .models import Productos, Proveedor, Categorias
from .serializers_productos import ProductoSerializer
from .uploads import (
    MAX_BULK_COLS,
    MAX_BULK_FILE_BYTES,
    MAX_BULK_ROWS,
    MAX_CELL_CHARS,
    validar_xlsx_zip_seguro,
)
import csv
import io
import xml.etree.ElementTree as ET
import zipfile
import openpyxl
from openpyxl.utils.exceptions import InvalidFileException
from django.http import Http404, HttpResponse
class ProductosAPIView(APIView):
    permission_classes = [IsProveedor]

    def get(self, request):
        tipo_catalogo = request.query_params.get('tipo_catalogo', None)
        proveedor_id = request.user.pk
        
        # Filtro base
        if proveedor_id:
            # Si se solicita explícitamente un proveedor (uso público/previsualización)
            productos = Productos.objects.filter(proveedor_id=proveedor_id)
        elif hasattr(request.user, 'proveedor'):
            # Si el usuario es proveedor y no hay ID, solo ve sus productos
            productos = Productos.objects.filter(proveedor=request.user.proveedor)
        else:
            # Para otros roles sin ID específico
            productos = Productos.objects.all()
            
        if tipo_catalogo:
            productos = productos.filter(tipo_catalogo=tipo_catalogo)
            
        serializer = ProductoSerializer(productos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        try:
            # Asignar proveedor logueado o tomar el primero si es entorno dev local
            proveedor = None
            if hasattr(request.user, 'proveedor'):
                proveedor = request.user.proveedor
            
            if not proveedor:
                return Response({"error": "No tienes una cuenta de proveedor activa."}, status=status.HTTP_403_FORBIDDEN)

            if not isinstance(request.data, dict):
                return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)

            data = {}
            for key in request.data.keys():
                if key in ['archivos_subidos', 'imagenes_eliminar']:
                    data[key] = request.data.getlist(key) if hasattr(request.data, 'getlist') else request.data.get(key)
                elif key == 'caracteristicas':
                    try:
                        data[key] = json.loads(request.data.get(key))
                    except:
                        data[key] = request.data.get(key)
                elif key == 'disponible':
                    data[key] = str(request.data.get(key)).lower() == 'true'
                else:
                    data[key] = request.data.get(key)
                    
            if proveedor:
                data['proveedor'] = proveedor.id

            serializer = ProductoSerializer(data=data)
            if serializer.is_valid():
                serializer.save(proveedor=proveedor)
                return Response({'mensaje': 'Producto guardado exitosamente.', 'producto': serializer.data}, status=status.HTTP_201_CREATED)
            return Response({'errores': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': 'Error interno; contacte al soporte.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ProductoDetalleAPIView(APIView):
    permission_classes = [IsProveedor]

    def put(self, request, pk):
        producto = get_object_or_404(Productos, pk=pk, proveedor_id=request.user.pk)
        
        # Verificar propiedad
        if hasattr(request.user, 'proveedor') and producto.proveedor != request.user.proveedor:
            return Response({"error": "No tienes permiso para modificar este producto."}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        data = {}
        for key in request.data.keys():
            if key in ['archivos_subidos', 'imagenes_eliminar']:
                data[key] = request.data.getlist(key) if hasattr(request.data, 'getlist') else request.data.get(key)
            elif key == 'caracteristicas':
                try:
                    data[key] = json.loads(request.data.get(key))
                except:
                    data[key] = request.data.get(key)
            elif key == 'disponible':
                data[key] = str(request.data.get(key)).lower() == 'true'
            else:
                data[key] = request.data.get(key)
        
        serializer = ProductoSerializer(producto, data=data, partial=True)
        if serializer.is_valid():
            serializer.save(proveedor=producto.proveedor)
            return Response({'mensaje': 'Producto actualizado con éxito.', 'producto': serializer.data}, status=status.HTTP_200_OK)
        return Response({'errores': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        producto = get_object_or_404(Productos, pk=pk, proveedor_id=request.user.pk)
        
        # Verificar propiedad
        if hasattr(request.user, 'proveedor') and producto.proveedor != request.user.proveedor:
            return Response({"error": "No tienes permiso para eliminar este producto."}, status=status.HTTP_403_FORBIDDEN)
            
        producto.disponible = False
        producto.save(update_fields=['disponible'])
        return Response({'mensaje': 'Producto eliminado correctamente.'}, status=status.HTTP_204_NO_CONTENT)

class CargaMasivaProductosAPIView(APIView):
    permission_classes = [IsProveedor]

    def get(self, request):
        # Generar plantilla Excel
        wb = openpyxl.Workbook()
        try:
            ws = wb.active
            ws.title = "Plantilla Productos"
            
            # Cabeceras
            headers = [
                "nombre", "sku", "stock", "precio", "disponible", 
                "categoria_id", "tipo_catalogo", "attr:Color", "attr:Talla", "attr:Material"
            ]
            ws.append(headers)
            
            # Fila de ejemplo
            ejemplo = [
                "Ejemplo de Producto", "SKU-001", 10, 50000, "true", 
                1, "turistas", "Rojo", "M", "Algodón"
            ]
            ws.append(ejemplo)
            
            # Ajustar ancho de columnas
            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except Exception:
                        pass
                adjusted_width = (max_length + 2)
                ws.column_dimensions[column].width = adjusted_width

            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename="plantilla_productos.xlsx"'
            wb.save(response)
            return response
        finally:
            wb.close()

    def post(self, request):
        try:
            if not hasattr(request.user, 'proveedor'):
                return Response({"error": "No tienes una cuenta de proveedor activa."}, status=status.HTTP_403_FORBIDDEN)

            proveedor = request.user.proveedor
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
            productos_a_crear = []
            errores = []

            def procesar_fila(fila, numero_fila):
                try:
                    cleaned_fila = {}
                    for k, v in fila.items():
                        if k:
                            key_clean = str(k).strip().lower()
                            if key_clean.startswith('attr:'):
                                key_clean = key_clean[5:].strip()
                            val_clean = str(v).strip() if v is not None else ""
                            if val_clean.lower() == 'none':
                                val_clean = ""
                            if len(val_clean) > MAX_CELL_CHARS:
                                errores.append(f"Fila {numero_fila}: La columna '{key_clean}' supera {MAX_CELL_CHARS} caracteres.")
                                return
                            cleaned_fila[key_clean] = val_clean

                    nombre = cleaned_fila.get('nombre', '')
                    sku = cleaned_fila.get('sku', '')
                    stock_str = cleaned_fila.get('stock', '0')
                    precio_str = cleaned_fila.get('precio', '')
                    disponible_str = cleaned_fila.get('disponible', 'true').lower()
                    categoria_id_str = cleaned_fila.get('categoria_id', '')
                    tipo_catalogo = cleaned_fila.get('tipo_catalogo', 'turistas').lower()

                    if not nombre or len(nombre) > 40:
                        errores.append(f"Fila {numero_fila}: El nombre es obligatorio y debe tener máximo 40 caracteres.")
                        return
                    if not sku or len(sku) > 150:
                        errores.append(f"Fila {numero_fila}: El SKU es obligatorio y debe tener máximo 150 caracteres.")
                        return

                    campos_base = {'nombre', 'sku', 'stock', 'precio', 'disponible', 'categoria_id', 'tipo_catalogo'}
                    caracteristicas = []
                    for key, value in cleaned_fila.items():
                        if key not in campos_base and value:
                            caracteristicas.append({"clave": key.capitalize(), "valor": value})

                    try:
                        if not stock_str:
                            stock = 0
                        else:
                            stock_dec = Decimal(stock_str)
                            if (
                                not stock_dec.is_finite()
                                or stock_dec != stock_dec.to_integral_value()
                                or stock_dec < 0
                                or stock_dec > 2147483647
                            ):
                                raise ValueError
                            stock = int(stock_dec)
                    except (InvalidOperation, ValueError):
                        errores.append(f"Fila {numero_fila}: El stock debe ser un entero mayor o igual a 0.")
                        return

                    try:
                        if not precio_str:
                            raise ValueError
                        precio = Decimal(precio_str)
                        if not precio.is_finite() or precio < Decimal('0.01') or precio > Decimal('9999999999.99'):
                            raise ValueError
                        precio = precio.quantize(Decimal('0.01'))
                    except (InvalidOperation, ValueError):
                        errores.append(f"Fila {numero_fila}: El precio debe ser un número válido mayor a 0.")
                        return

                    disponible = disponible_str in ['true', '1', 'si', 'yes', 's', 't']
                    if tipo_catalogo not in ['turistas', 'agencias']:
                        tipo_catalogo = 'turistas'

                    categoria = None
                    if categoria_id_str:
                        try:
                            cat_dec = Decimal(categoria_id_str)
                            if not cat_dec.is_finite() or cat_dec != cat_dec.to_integral_value() or cat_dec <= 0:
                                raise ValueError
                            cat_id = int(cat_dec)
                            if cat_id > 2147483647:
                                raise ValueError
                            categoria = Categorias.objects.filter(id=cat_id).first()
                        except (InvalidOperation, ValueError):
                            categoria = None
                        if not categoria:
                            errores.append(f"Fila {numero_fila}: Categoría '{categoria_id_str}' no encontrada o inválida.")
                            return
                    else:
                        categoria = Categorias.objects.order_by('id').first()
                        if not categoria:
                            errores.append(f"Fila {numero_fila}: Debe indicar una categoria_id válida.")
                            return

                    productos_a_crear.append(Productos(
                        nombre=nombre,
                        sku=sku,
                        stock=stock,
                        precio=precio,
                        disponible=disponible,
                        categorias=categoria,
                        proveedor=proveedor,
                        tipo_catalogo=tipo_catalogo,
                        caracteristicas=caracteristicas,
                    ))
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

            if productos_a_crear:
                with transaction.atomic():
                    Productos.objects.bulk_create(productos_a_crear)

            return Response({
                "mensaje": f"Se crearon {len(productos_a_crear)} productos exitosamente.",
                "errores": errores,
                "creados": len(productos_a_crear)
            }, status=status.HTTP_200_OK)

        except (Http404, APIException):
            raise
        except Exception:
            return Response({'error': 'Error al procesar el archivo.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# APEX POS

## Ejecución

- Ejecuta run.bat para iniciar la aplicación.
- Usuario administrador por defecto: admin / admin123

## v0.5.2 — Ventas inteligentes

### Cambios realizados
- Búsqueda unificada por código interno, código de barras y nombre.
- Autocompletado de nombre, precio y presentación al localizar un producto.
- Agregado de productos con Enter y doble clic desde el carrito.
- Validación de stock antes de agregar y cálculo de cambio automático.

### Archivos modificados
- [services/product_service.py](services/product_service.py)
- [repositories/product_repository.py](repositories/product_repository.py)
- [models/product.py](models/product.py)
- [database/connection.py](database/connection.py)
- [views/dashboard/sales_window.py](views/dashboard/sales_window.py)
- [tests/test_product_service.py](tests/test_product_service.py)
- [tests/test_sales_service.py](tests/test_sales_service.py)

### Pruebas ejecutadas
- python -m unittest discover -s tests -v

### Errores corregidos
- Se corrigió la búsqueda que no encontraba productos por código de barras.
- Se fortaleció la validación de stock y cambio al registrar ventas.

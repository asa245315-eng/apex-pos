from database.connection import SessionLocal
from repositories.product_repository import ProductRepository


class ProductService:
    def __init__(self):
        self.session_factory = SessionLocal

    def create_product(self, data):
        self._validate(data)
        session = self.session_factory()
        try:
            repo = ProductRepository(session)
            if repo.get_by_code(data.get("codigo")):
                raise ValueError("El código ya existe")
            product = repo.create(self._normalize(data))
            return self._to_dict(product)
        finally:
            session.close()

    def get_all_products(self):
        session = self.session_factory()
        try:
            repo = ProductRepository(session)
            return [self._to_dict(product) for product in repo.get_all()]
        finally:
            session.close()

    def search_products(self, term):
        if not term:
            return self.get_all_products()
        session = self.session_factory()
        try:
            repo = ProductRepository(session)
            return [self._to_dict(product) for product in repo.search(term)]
        finally:
            session.close()

    def update_product(self, product_id, data):
        self._validate(data)
        session = self.session_factory()
        try:
            repo = ProductRepository(session)
            product = repo.update(product_id, self._normalize(data))
            return self._to_dict(product) if product else None
        finally:
            session.close()

    def deactivate_product(self, product_id):
        session = self.session_factory()
        try:
            repo = ProductRepository(session)
            product = repo.deactivate(product_id)
            return self._to_dict(product) if product else None
        finally:
            session.close()

    def _validate(self, data):
        if not data.get("nombre"):
            raise ValueError("El nombre es obligatorio")
        if not data.get("codigo"):
            raise ValueError("El código es obligatorio")
        if data.get("precio_compra") is not None and data.get("precio_compra") < 0:
            raise ValueError("El precio de compra no puede ser negativo")
        if data.get("precio_venta") is not None and data.get("precio_venta") < 0:
            raise ValueError("El precio de venta no puede ser negativo")
        if data.get("stock_actual") is not None and data.get("stock_actual") < 0:
            raise ValueError("El stock actual no puede ser negativo")
        if data.get("stock_minimo") is not None and data.get("stock_minimo") < 0:
            raise ValueError("El stock mínimo no puede ser negativo")

    def _normalize(self, data):
        barcode_value = data.get("codigo_barras")
        if barcode_value is None:
            barcode_value = data.get("barcode")
        iva_value = data.get("iva")
        if iva_value is None:
            iva_value = 0
        return {
            "codigo": str(data.get("codigo", "")).strip(),
            "nombre": str(data.get("nombre", "")).strip(),
            "descripcion": str(data.get("descripcion", "") or ""),
            "categoria": str(data.get("categoria", "") or ""),
            "marca": str(data.get("marca", "") or ""),
            "unidad_medida": str(data.get("unidad_medida", "") or ""),
            "codigo_barras": str(barcode_value or "").strip() or None,
            "iva": float(iva_value or 0),
            "iva_aplicable": bool(data.get("iva_aplicable", True)),
            "precio_compra": float(data.get("precio_compra", 0) or 0),
            "precio_venta": float(data.get("precio_venta", 0) or 0),
            "stock_actual": float(data.get("stock_actual", 0) or 0),
            "stock_minimo": float(data.get("stock_minimo", 0) or 0),
            "activo": bool(data.get("activo", True)),
        }

    def _to_dict(self, product):
        return {
            "id": product.id,
            "codigo": product.codigo,
            "nombre": product.nombre,
            "descripcion": product.descripcion,
            "categoria": product.categoria,
            "marca": product.marca,
            "unidad_medida": product.unidad_medida,
            "codigo_barras": product.codigo_barras,
            "iva": product.iva,
            "iva_aplicable": product.iva_aplicable,
            "precio_compra": product.precio_compra,
            "precio_venta": product.precio_venta,
            "stock_actual": product.stock_actual,
            "stock_minimo": product.stock_minimo,
            "activo": product.activo,
        }

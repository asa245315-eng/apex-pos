from database.connection import SessionLocal
from models.cash_session import CashSession
from models.inventory_movement import InventoryMovement
from models.product import Product
from models.sale import Sale
from models.sale_detail import SaleDetail
from services.tax_service import TaxService


class SalesService:
    def __init__(self):
        self.session_factory = SessionLocal
        self.tax_service = TaxService()

    def register_sale(self, data, user_name):
        self._validate(data)
        session = self.session_factory()
        try:
            products = []
            subtotal = 0.0
            discount = self._parse_number(data.get("discount"), "El descuento debe ser numérico")
            discount_type = self.tax_service.normalize_discount_type(data.get("discount_type", "fixed"))
            if discount < 0:
                raise ValueError("El descuento no puede ser negativo")
            if discount_type == "percentage" and discount > 100:
                raise ValueError("El descuento porcentual no puede superar 100%")
            payment_method = data.get("payment_method", "efectivo")
            amount_received = data.get("amount_received")

            cash_session_id = data.get("cash_session_id")
            if cash_session_id is not None:
                cash_session = (
                    session.query(CashSession)
                    .filter(CashSession.id == cash_session_id, CashSession.status == "open")
                    .first()
                )
                if not cash_session:
                    raise ValueError("La caja asociada no está abierta")
                if cash_session.user_name != user_name:
                    raise ValueError("La venta no pertenece a la caja abierta de este usuario")
            else:
                cash_session = (
                    session.query(CashSession)
                    .filter(CashSession.user_name == user_name, CashSession.status == "open")
                    .order_by(CashSession.id.desc())
                    .first()
                )
                if cash_session is not None:
                    cash_session_id = cash_session.id

            aggregated_stock = {}
            for item in data.get("products", []):
                product_id = item.get("product_id")
                product = session.query(Product).filter(Product.id == product_id).first()
                if not product:
                    raise ValueError("Producto inexistente")
                if not product.activo:
                    raise ValueError(f"El producto {product.nombre} no está activo")
                qty = float(item.get("quantity") or 0)
                if qty <= 0:
                    raise ValueError("La cantidad debe ser mayor que cero")
                aggregated_stock[product.id] = aggregated_stock.get(product.id, 0.0) + qty
                if product.stock_actual < qty:
                    raise ValueError(f"Stock insuficiente para {product.nombre}")

                line_total = float(item.get("unit_price") or 0) * qty
                subtotal += line_total
                products.append(
                    {
                        "product_id": product.id,
                        "code": product.codigo,
                        "name": product.nombre,
                        "quantity": qty,
                        "unit_name": item.get("unit_name", "Pieza"),
                        "unit_quantity": float(item.get("unit_quantity") or 1),
                        "unit_price": float(item.get("unit_price") or 0),
                        "line_total": line_total,
                        "tax_exempt": not bool(product.iva_aplicable),
                    }
                )

            for product_id, total_qty in aggregated_stock.items():
                product = session.query(Product).filter(Product.id == product_id).first()
                if product.stock_actual < total_qty:
                    raise ValueError(f"Stock insuficiente para {product.nombre}")

            if discount_type == "fixed" and discount > subtotal:
                raise ValueError("El descuento fijo no puede superar el importe aplicable")

            calculation = self.tax_service.calculate_sale(products, discount, discount_type)
            total = calculation["total"]
            if amount_received is None:
                amount_received = total
            else:
                amount_received = self._parse_number(amount_received, "El importe recibido debe ser numérico")
                if amount_received < 0:
                    raise ValueError("El importe recibido no puede ser negativo")
                if amount_received < total:
                    raise ValueError("El importe recibido es menor al total")

            sale = Sale(
                user_name=user_name,
                cash_session_id=cash_session_id,
                subtotal=subtotal,
                discount=calculation["discount"],
                discount_type=calculation["discount_type"],
                iva=calculation["iva"],
                total=total,
                payment_method=payment_method,
                amount_received=amount_received,
                change=round(amount_received - total, 2),
            )
            session.add(sale)
            session.flush()

            for index, product_data in enumerate(products):
                line_calculation = calculation["lines"][index]
                session.add(
                    SaleDetail(
                        sale_id=sale.id,
                        product_id=product_data["product_id"],
                        quantity=product_data["quantity"],
                        unit_name=product_data["unit_name"],
                        unit_quantity=product_data["unit_quantity"],
                        unit_price=product_data["unit_price"],
                        line_total=product_data["line_total"],
                        discount=line_calculation["discount"],
                        discount_type=calculation["discount_type"],
                        iva_rate=line_calculation["iva_rate"],
                        iva=line_calculation["iva"],
                    )
                )

            for product_id, total_qty in aggregated_stock.items():
                product = session.query(Product).filter(Product.id == product_id).first()
                product.stock_actual = float(product.stock_actual or 0) - float(total_qty)
                session.add(
                    InventoryMovement(
                        product_id=product.id,
                        movement_type="venta",
                        quantity=-float(total_qty),
                        user_name=user_name,
                        observations=f"Venta #{sale.id}",
                    )
                )

            session.flush()
            session.commit()

            return {
                "id": sale.id,
                "user_name": sale.user_name,
                "cash_session_id": sale.cash_session_id,
                "subtotal": subtotal,
                "discount": calculation["discount"],
                "discount_type": calculation["discount_type"],
                "iva": calculation["iva"],
                "total": total,
                "payment_method": payment_method,
                "amount_received": amount_received,
                "change": round(amount_received - total, 2),
                "items": calculation["lines"],
            }
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def calculate_change(self, total, amount_received):
        amount_received = self._parse_number(amount_received, "El importe recibido debe ser numérico")
        if amount_received < 0:
            raise ValueError("El importe recibido no puede ser negativo")
        if amount_received < total:
            raise ValueError("El importe recibido es menor al total")
        return round(amount_received - total, 2)

    def _validate(self, data):
        products = data.get("products") or []
        if not products:
            raise ValueError("La venta no puede estar vacía")
        if data.get("discount") is None:
            raise ValueError("El descuento es obligatorio")

    def _parse_number(self, value, message):
        try:
            return float(value)
        except (TypeError, ValueError):
            raise ValueError(message)

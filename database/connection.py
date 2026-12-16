from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from config.settings import get_database_path
from database.base import Base


def _get_engine():
    db_path = get_database_path()
    return create_engine(f"sqlite:///{db_path}", echo=False, future=True)


ENGINE = _get_engine()
SessionLocal = sessionmaker(bind=ENGINE, autoflush=False, autocommit=False)


def reset_database():
    global ENGINE, SessionLocal

    if "ENGINE" in globals():
        ENGINE.dispose()

    db_path = Path(get_database_path())
    if db_path.exists():
        try:
            db_path.unlink()
        except PermissionError:
            # If file is locked, try to drop all tables via a temporary engine to reset schema
            try:
                from sqlalchemy import create_engine

                tmp_engine = create_engine(f"sqlite:///{db_path}", echo=False, future=True)
                Base.metadata.drop_all(bind=tmp_engine)
                tmp_engine.dispose()
            except Exception:
                pass

    ENGINE = _get_engine()
    SessionLocal = sessionmaker(bind=ENGINE, autoflush=False, autocommit=False)
    init_db()


def init_db():
    db_path = Path(get_database_path())
    db_path.parent.mkdir(parents=True, exist_ok=True)
    from models.user import User  # noqa: F401
    from models.product import Product  # noqa: F401
    from models.cash_session import CashSession  # noqa: F401
    from models.cash_movement import CashMovement  # noqa: F401
    from models.sale import Sale  # noqa: F401
    from models.sale_detail import SaleDetail  # noqa: F401

    Base.metadata.create_all(bind=ENGINE)
    _ensure_product_columns()
    _ensure_sales_columns()
    _ensure_test_product()

    from repositories.user_repository import UserRepository

    session = SessionLocal()
    try:
        UserRepository(session).create_admin_if_missing()
    finally:
        session.close()


def _ensure_test_product():
    try:
        from services.product_service import ProductService

        product_service = ProductService()
        existing = product_service.search_products("TEST-IVA-001")
        match = next((item for item in existing if item.get("codigo") == "TEST-IVA-001"), None)
        if match:
            if not bool(match.get("iva_aplicable", True)):
                product_service.update_product(match["id"], {
                    "codigo": match["codigo"],
                    "nombre": match["nombre"],
                    "descripcion": match.get("descripcion", ""),
                    "categoria": match.get("categoria", ""),
                    "marca": match.get("marca", ""),
                    "unidad_medida": match.get("unidad_medida", "Pieza"),
                    "codigo_barras": match.get("codigo_barras"),
                    "iva": match.get("iva", 0.0),
                    "iva_aplicable": True,
                    "precio_compra": match.get("precio_compra", 0.0),
                    "precio_venta": match.get("precio_venta", 0.0),
                    "stock_actual": match.get("stock_actual", 0),
                    "stock_minimo": match.get("stock_minimo", 0),
                    "activo": match.get("activo", True),
                })
            return

        product_service.create_product({
            "codigo": "TEST-IVA-001",
            "nombre": "Producto de prueba IVA",
            "descripcion": "Producto técnico para pruebas de IVA y descuentos",
            "categoria": "Pruebas",
            "marca": "Apex POS",
            "unidad_medida": "Pieza",
            "precio_compra": 50.0,
            "precio_venta": 100.0,
            "stock_actual": 20,
            "stock_minimo": 1,
            "activo": True,
            "iva_aplicable": True,
        })
    except Exception:
        pass


def _ensure_product_columns():
    inspector = inspect(ENGINE)
    if "productos" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("productos")}
    with ENGINE.begin() as connection:
        if "codigo_barras" not in columns:
            connection.execute(text("ALTER TABLE productos ADD COLUMN codigo_barras VARCHAR(100)"))
        if "iva" not in columns:
            connection.execute(text("ALTER TABLE productos ADD COLUMN iva FLOAT DEFAULT 0.0"))
        if "iva_aplicable" not in columns:
            connection.execute(text("ALTER TABLE productos ADD COLUMN iva_aplicable BOOLEAN DEFAULT 1"))


def _ensure_sales_columns():
    additions = {
        "sales": {
            "cash_session_id": "INTEGER DEFAULT NULL",
            "discount_type": "VARCHAR(20) DEFAULT 'fixed'",
            "iva": "FLOAT DEFAULT 0.0",
            "payment_method": "VARCHAR(30) DEFAULT 'efectivo'",
            "amount_received": "FLOAT DEFAULT 0.0",
            "change": "FLOAT DEFAULT 0.0",
        },
        "sale_details": {
            "discount": "FLOAT DEFAULT 0.0",
            "discount_type": "VARCHAR(20) DEFAULT 'fixed'",
            "iva_rate": "FLOAT DEFAULT 0.0",
            "iva": "FLOAT DEFAULT 0.0",
        },
    }
    inspector = inspect(ENGINE)
    with ENGINE.begin() as connection:
        for table, columns_to_add in additions.items():
            if table not in inspector.get_table_names():
                continue
            columns = {column["name"] for column in inspector.get_columns(table)}
            for column, definition in columns_to_add.items():
                if column not in columns:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}"))

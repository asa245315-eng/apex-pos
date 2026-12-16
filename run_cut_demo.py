from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[0]
sys.path.insert(0, str(ROOT))

from database.connection import reset_database, SessionLocal
from repositories.cash_repository import CashRepository
from services.cash_service import CashService
from services.product_service import ProductService
from services.sales_service import SalesService


def run_demo():
    reset_database()
    session = SessionLocal()
    repo = CashRepository(session)
    service = CashService(repo)

    print('Opening register...')
    cs = service.open_register('demo_user', 50.0, 'Demo apertura')
    print('Opened:', cs.id, cs.opened_at)

    print('Creating product...')
    psvc = ProductService()
    product = psvc.create_product({
        'codigo': 'D100',
        'nombre': 'Demo Product',
        'descripcion': '',
        'categoria': 'Demo',
        'marca': 'Demo',
        'unidad_medida': 'pieza',
        'precio_compra': 1,
        'precio_venta': 25,
        'stock_actual': 10,
        'stock_minimo': 1,
        'activo': True,
    })
    print('Product id:', product['id'])

    print('Registering sale...')
    ssvc = SalesService()
    sale = ssvc.register_sale({
        'products': [
            {
                'product_id': product['id'],
                'quantity': 2,
                'unit_name': 'Pieza',
                'unit_quantity': 1,
                'unit_price': 25,
            }
        ],
        'discount': 0,
        'amount_received': 50,
    }, 'demo_user')
    print('Sale id:', sale['id'], 'total:', sale['total'])

    print('Closing register...')
    closed = service.close_register(cs.id, 100.0, 'Demo cierre')
    print('Closed:', closed.id, closed.total_sales, closed.expected_amount, closed.difference)

    print('Generating cut report...')
    report = service.generate_cut_report(closed.id)
    print('PDF path:', report['pdf_path'])
    print('Summary:', report['summary'])

    session.close()


if __name__ == '__main__':
    run_demo()

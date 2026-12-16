from repositories.sale_repository import SaleRepository
from services.ticket_service import TicketService
from models.sale import Sale


class SalesHistoryService:
    def __init__(self, repository, ticket_service=None):
        self.repository = repository
        self.ticket_service = ticket_service or TicketService()

    def list_sales(self, folio=None, start_date=None, end_date=None, session_id=None):
        sales = self.repository.get_sales(folio, start_date, end_date, session_id)
        results = []
        for sale in sales:
            summary = self._sale_summary(sale)
            ticket_path = self.ticket_service.find_pdf_path(sale.id, sale.created_at)
            summary["ticket_path"] = str(ticket_path) if ticket_path else None
            results.append(summary)
        return results

    def get_sale_detail(self, sale_id):
        sale = self.repository.session.query(Sale).filter_by(id=sale_id).first()
        if sale is None:
            raise ValueError("Venta no encontrada")
        cash_session = self.repository.get_cash_session(sale.cash_session_id)
        ticket_path = self.ticket_service.find_pdf_path(sale.id, sale.created_at)
        return {
            **self._sale_summary(sale),
            "ticket_path": str(ticket_path) if ticket_path else None,
            "discount": sale.discount,
            "discount_type": sale.discount_type,
            "subtotal": sale.subtotal,
            "iva": sale.iva,
            "amount_received": sale.amount_received,
            "change": sale.change,
            "cash_session_id": sale.cash_session_id,
            "cash_session_user": cash_session.user_name if cash_session else None,
            "cash_session_status": cash_session.status if cash_session else None,
            "items": self.repository.get_sale_details(sale.id),
        }

    @staticmethod
    def _sale_summary(sale):
        created_at = sale.created_at
        return {
            "id": sale.id,
            "folio": f"V-{sale.id:06d}",
            "created_at": created_at,
            "user_name": sale.user_name,
            "total": sale.total,
            "payment_method": sale.payment_method,
            "cash_session_id": sale.cash_session_id,
        }
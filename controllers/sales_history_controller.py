class SalesHistoryController:
    def __init__(self, service):
        self.service = service

    def list_sales(self, folio=None, start_date=None, end_date=None, session_id=None):
        return self.service.list_sales(folio, start_date, end_date, session_id)

    def get_sale_detail(self, sale_id):
        return self.service.get_sale_detail(sale_id)

    def find_ticket_pdf(self, sale_id):
        return self.service.ticket_service.find_pdf_path(sale_id)

    def regenerate_ticket(self, sale_id):
        return self.service.ticket_service.regenerate_ticket(sale_id)
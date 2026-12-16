from services.ticket_service import TicketService


class TicketController:
    def __init__(self, view):
        self.view = view
        self.service = TicketService()

    def generate_ticket(self, sale_id):
        try:
            return self.service.generate_ticket(sale_id)
        except ValueError as exc:
            self.view.show_error(str(exc))
            return None

    def preview_ticket(self, sale_id):
        try:
            return self.service.preview_ticket(sale_id)
        except ValueError as exc:
            self.view.show_error(str(exc))
            return None

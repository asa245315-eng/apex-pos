from services.cash_service import CashService


class CashController:
    def __init__(self, cash_service: CashService):
        self.cash_service = cash_service

    def open_register(self, user_name, opening_amount, notes=None):
        return self.cash_service.open_register(user_name, opening_amount, notes)

    def close_register(self, session_id, counted_amount, notes=None):
        return self.cash_service.close_register(session_id, counted_amount, notes)

    def generate_cut_report(self, session_id, notes=None):
        return self.cash_service.generate_cut_report(session_id, notes)

    def add_movement(self, session_id, user_name, movement_type, amount, notes=None):
        return self.cash_service.add_movement(session_id, user_name, movement_type, amount, notes)

    def get_current_session(self, user_name):
        return self.cash_service.get_current_session(user_name)

    def get_last_closed_session(self, user_name):
        return self.cash_service.get_last_closed_session(user_name)

    def get_session_history(self, session_id):
        return self.cash_service.get_session_history(session_id)

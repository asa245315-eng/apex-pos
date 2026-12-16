from sqlalchemy.orm import Session

from models.cash_movement import CashMovement
from models.cash_session import CashSession
from sqlalchemy import text
from models.sale import Sale


class CashRepository:
    def __init__(self, session: Session):
        self.session = session

    def open_session(self, session_data):
        cash_session = CashSession(**session_data)
        self.session.add(cash_session)
        self.session.commit()
        self.session.refresh(cash_session)
        return cash_session

    def get_open_session(self, user_name):
        return (
            self.session.query(CashSession)
            .filter(CashSession.user_name == user_name, CashSession.status == "open")
            .order_by(CashSession.id.desc())
            .first()
        )

    def get_last_closed_session(self, user_name):
        return (
            self.session.query(CashSession)
            .filter(CashSession.user_name == user_name, CashSession.status == "closed")
            .order_by(CashSession.closed_at.desc())
            .first()
        )

    def get_session(self, session_id):
        return self.session.query(CashSession).filter(CashSession.id == session_id).first()

    def close_session(self, session_id, data):
        session_record = self.get_session(session_id)
        if not session_record:
            return None
        session_record.total_sales = data.get("total_sales", session_record.total_sales)
        session_record.cash_received = data.get("cash_received", session_record.cash_received)
        session_record.other_payments = data.get("other_payments", session_record.other_payments)
        session_record.initial_amount = data.get("initial_amount", session_record.initial_amount)
        session_record.expected_amount = data.get("expected_amount", session_record.expected_amount)
        session_record.counted_amount = data.get("counted_amount", session_record.counted_amount)
        session_record.difference = data.get("difference", session_record.difference)
        session_record.status = "closed"
        session_record.closed_at = data.get("closed_at")
        session_record.notes = data.get("notes")
        self.session.commit()
        self.session.refresh(session_record)
        return session_record

    def add_movement(self, movement_data):
        movement = CashMovement(**movement_data)
        self.session.add(movement)
        self.session.commit()
        self.session.refresh(movement)
        return movement

    def get_sales_total(self):
        result = self.session.query(Sale).with_entities(Sale.total).all()
        return sum(float(total[0] or 0) for total in result)

    def get_sales_count(self):
        return self.session.query(Sale).count()

    def get_sales_for_session(self, cash_session_id):
        return (
            self.session.query(Sale)
            .filter(Sale.cash_session_id == cash_session_id)
            .order_by(Sale.created_at.desc())
            .all()
        )

    def get_sales_total_for_session(self, cash_session):
        if cash_session is None:
            return 0.0

        rows = self.session.execute(
            text("SELECT total FROM sales WHERE cash_session_id = :session_id"),
            {"session_id": cash_session.id},
        ).fetchall()
        if rows:
            return sum(float(r[0] or 0.0) for r in rows)

        opened_str = cash_session.opened_at.strftime("%Y-%m-%d %H:%M:%S")
        params = {"user": cash_session.user_name, "opened": opened_str}
        if cash_session.closed_at:
            closed_str = cash_session.closed_at.strftime("%Y-%m-%d %H:%M:%S")
            params["closed"] = closed_str
            rows = self.session.execute(
                text(
                    "SELECT total FROM sales WHERE user_name = :user AND created_at >= :opened AND created_at <= :closed"
                ),
                params,
            ).fetchall()
        else:
            rows = self.session.execute(
                text("SELECT total FROM sales WHERE user_name = :user AND created_at >= :opened"), params
            ).fetchall()
        return sum(float(r[0] or 0.0) for r in rows)

    def get_sales_count_for_session(self, cash_session):
        if cash_session is None:
            return 0

        rows = self.session.execute(
            text("SELECT id FROM sales WHERE cash_session_id = :session_id"),
            {"session_id": cash_session.id},
        ).fetchall()
        if rows:
            return len(rows)

        opened_str = cash_session.opened_at.strftime("%Y-%m-%d %H:%M:%S")
        params = {"user": cash_session.user_name, "opened": opened_str}
        if cash_session.closed_at:
            closed_str = cash_session.closed_at.strftime("%Y-%m-%d %H:%M:%S")
            params["closed"] = closed_str
            rows = self.session.execute(
                text(
                    "SELECT id FROM sales WHERE user_name = :user AND created_at >= :opened AND created_at <= :closed"
                ),
                params,
            ).fetchall()
        else:
            rows = self.session.execute(
                text("SELECT id FROM sales WHERE user_name = :user AND created_at >= :opened"), params
            ).fetchall()
        return len(rows)

    def get_movements(self, session_id):
        return (
            self.session.query(CashMovement)
            .filter(CashMovement.session_id == session_id)
            .order_by(CashMovement.created_at.desc())
            .all()
        )

from datetime import datetime
import os
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from config.settings import ROOT_DIR
from repositories.cash_repository import CashRepository


class CashService:
    def __init__(self, repository: CashRepository):
        self.repository = repository

    def open_register(self, user_name, opening_amount, notes=None):
        if not user_name or not user_name.strip():
            raise ValueError("El usuario es obligatorio")
        if opening_amount < 0:
            raise ValueError("El monto inicial no puede ser negativo")
        existing = self.repository.get_open_session(user_name)
        if existing:
            raise ValueError("Ya existe una caja abierta para este usuario")

        now = datetime.now()
        session_data = {
            "user_name": user_name,
            "opened_at": now,
            "opening_amount": opening_amount,
            "initial_amount": opening_amount,
            "expected_amount": opening_amount,
            "counted_amount": opening_amount,
            "difference": 0.0,
            "status": "open",
            "notes": notes,
        }
        cash_session = self.repository.open_session(session_data)
        self.repository.add_movement(
            {
                "session_id": cash_session.id,
                "user_name": user_name,
                "movement_type": "apertura",
                "amount": opening_amount,
                "notes": notes,
            }
        )
        return cash_session

    def close_register(self, session_id, counted_amount, notes=None):
        if session_id is None:
            raise ValueError("La sesión de caja es obligatoria")
        if counted_amount < 0:
            raise ValueError("El monto contado no puede ser negativo")

        session_record = self.repository.get_session(session_id)
        if not session_record:
            raise ValueError("No existe la caja seleccionada")
        if session_record.status != "open":
            raise ValueError("La caja ya está cerrada")

        total_sales = self.repository.get_sales_total_for_session(session_record)
        cash_received = total_sales
        other_payments = 0.0
        expected_amount = float(session_record.opening_amount) + float(total_sales)
        difference = float(counted_amount) - expected_amount

        close_data = {
            "total_sales": total_sales,
            "cash_received": cash_received,
            "other_payments": other_payments,
            "initial_amount": session_record.opening_amount,
            "expected_amount": expected_amount,
            "counted_amount": counted_amount,
            "difference": difference,
            "closed_at": datetime.now(),
            "notes": notes,
        }
        closed_session = self.repository.close_session(session_id, close_data)
        self.repository.add_movement(
            {
                "session_id": session_id,
                "user_name": session_record.user_name,
                "movement_type": "cierre",
                "amount": counted_amount,
                "notes": notes,
            }
        )
        return closed_session

    def generate_cut_report(self, session_id, notes=None):
        session_record = self.repository.get_session(session_id)
        if not session_record:
            raise ValueError("No existe la caja seleccionada")
        if session_record.status != "closed":
            raise ValueError("El corte solo puede generarse tras cerrar la caja")

        total_sales = float(session_record.total_sales or 0.0)
        ticket_count = self.repository.get_sales_count_for_session(session_record)
        cash_received = float(session_record.cash_received or 0.0)
        other_payments = float(session_record.other_payments or 0.0)

        summary = {
            "session_id": session_record.id,
            "user_name": session_record.user_name,
            "opened_at": session_record.opened_at,
            "closed_at": session_record.closed_at,
            "total_sales": total_sales,
            "tickets": ticket_count,
            "cash_received": cash_received,
            "other_payments": other_payments,
            "initial_amount": float(session_record.initial_amount or 0.0),
            "expected_amount": float(session_record.expected_amount or 0.0),
            "counted_amount": float(session_record.counted_amount or 0.0),
            "difference": float(session_record.difference or 0.0),
        }

        pdf_path = self._save_cut_pdf(session_record, summary)
        self.repository.add_movement(
            {
                "session_id": session_id,
                "user_name": session_record.user_name,
                "movement_type": "corte",
                "amount": total_sales,
                "notes": notes,
            }
        )
        return {
            "summary": summary,
            "pdf_path": str(pdf_path),
        }

    def get_session_history(self, session_id):
        return self.repository.get_movements(session_id)

    def get_current_session(self, user_name):
        return self.repository.get_open_session(user_name)

    def get_last_closed_session(self, user_name):
        return self.repository.get_last_closed_session(user_name)

    def _save_cut_pdf(self, session_record, summary):
        output_dir = Path(os.environ.get("APEX_POS_REPORTS_PATH", ROOT_DIR / "reports"))
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"cut_report_{session_record.id}.pdf"
        pdf = canvas.Canvas(str(output_path), pagesize=letter)
        y = 760
        pdf.setFont("Helvetica", 10)
        pdf.drawString(50, y, "Corte de caja")
        y -= 24
        pdf.drawString(50, y, f"Usuario: {summary['user_name']}")
        y -= 18
        pdf.drawString(50, y, f"Apertura: {summary['opened_at'].strftime('%d/%m/%Y %H:%M:%S')}")
        y -= 18
        pdf.drawString(50, y, f"Cierre: {summary['closed_at'].strftime('%d/%m/%Y %H:%M:%S')}")
        y -= 24
        pdf.drawString(50, y, f"Total vendido: ${summary['total_sales']:.2f}")
        y -= 18
        pdf.drawString(50, y, f"Tickets: {summary['tickets']}")
        y -= 18
        pdf.drawString(50, y, f"Efectivo recibido: ${summary['cash_received']:.2f}")
        y -= 18
        pdf.drawString(50, y, f"Otros pagos: ${summary['other_payments']:.2f}")
        y -= 18
        pdf.drawString(50, y, f"Monto inicial: ${summary['initial_amount']:.2f}")
        y -= 18
        pdf.drawString(50, y, f"Monto esperado: ${summary['expected_amount']:.2f}")
        y -= 18
        pdf.drawString(50, y, f"Monto contado: ${summary['counted_amount']:.2f}")
        y -= 18
        pdf.drawString(50, y, f"Diferencia: ${summary['difference']:.2f}")
        pdf.save()
        return output_path

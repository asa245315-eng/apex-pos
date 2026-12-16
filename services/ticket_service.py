import os
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from config.settings import ROOT_DIR, load_settings
from database import connection
from models.product import Product
from models.sale import Sale
from models.sale_detail import SaleDetail


class TicketService:
    def __init__(self, session_factory=None):
        self.session_factory = session_factory or (lambda: connection.SessionLocal())

    def generate_ticket(self, sale_id):
        session = self.session_factory()
        try:
            sale = session.query(Sale).filter(Sale.id == sale_id).first()
            if not sale:
                raise ValueError("Venta inexistente")

            created_at = sale.created_at or datetime.now()
            lines = self._build_ticket_lines(session, sale, created_at)
            pdf_path = self.find_pdf_path(sale.id, created_at)
            if pdf_path is None:
                pdf_path = self._save_pdf_ticket(sale.id, created_at, lines)
            text_path = self._save_text_ticket(sale.id, created_at, lines)
            return {
                "sale_id": sale.id,
                "folio": self._build_folio(sale.id),
                "text_path": text_path,
                "pdf_path": str(pdf_path),
                "content": "\n".join(lines),
            }
        finally:
            session.close()

    def preview_ticket(self, sale_id):
        session = self.session_factory()
        try:
            sale = session.query(Sale).filter(Sale.id == sale_id).first()
            if not sale:
                raise ValueError("Venta inexistente")
            created_at = sale.created_at or datetime.now()
            return "\n".join(self._build_ticket_lines(session, sale, created_at))
        finally:
            session.close()

    def reprint_ticket(self, sale_id):
        return self.generate_ticket(sale_id)

    def find_pdf_path(self, sale_id, created_at=None):
        if created_at is None:
            session = self.session_factory()
            try:
                sale = session.query(Sale).filter(Sale.id == sale_id).first()
                if not sale:
                    return None
                created_at = sale.created_at or datetime.now()
            finally:
                session.close()

        new_path = self._base_ticket_dir(created_at) / f"V-{sale_id:06d}.pdf"
        if new_path.is_file():
            return new_path

        legacy_root = Path(os.environ.get("APEX_POS_LEGACY_TICKETS_PATH", ROOT_DIR / "reports"))
        legacy_path = legacy_root / f"ticket_{sale_id}.pdf"
        return legacy_path if legacy_path.is_file() else None

    def regenerate_ticket(self, sale_id):
        session = self.session_factory()
        try:
            sale = session.query(Sale).filter(Sale.id == sale_id).first()
            if not sale:
                raise ValueError("Venta inexistente")
            created_at = sale.created_at or datetime.now()
            existing_path = self.find_pdf_path(sale.id, created_at)
            if existing_path is not None:
                return {"sale_id": sale.id, "folio": self._build_folio(sale.id), "pdf_path": str(existing_path)}

            lines = self._build_ticket_lines(session, sale, created_at)
            pdf_path = self._save_pdf_ticket(sale.id, created_at, lines)
            return {"sale_id": sale.id, "folio": self._build_folio(sale.id), "pdf_path": str(pdf_path)}
        finally:
            session.close()

    def _build_folio(self, sale_id):
        return f"V-{sale_id:06d}"

    def _base_ticket_dir(self, created_at):
        override = os.environ.get("APEX_POS_TICKETS_PATH")
        if override:
            root = Path(override).expanduser()
        else:
            root = ROOT_DIR / "data" / "tickets"
        return root / str(created_at.year) / str(created_at.month).zfill(2)

    def _save_text_ticket(self, sale_id, created_at, lines):
        output_dir = self._base_ticket_dir(created_at)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"V-{sale_id:06d}.txt"
        if not output_path.exists():
            output_path.write_text("\n".join(lines), encoding="utf-8")
        return output_path

    def _save_pdf_ticket(self, sale_id, created_at, lines):
        output_dir = self._base_ticket_dir(created_at)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"V-{sale_id:06d}.pdf"
        if output_path.exists():
            return output_path
        pdf = canvas.Canvas(str(output_path), pagesize=letter)
        y = 760
        for line in lines:
            pdf.drawString(50, y, line)
            y -= 14
        pdf.save()
        return output_path

    def _build_ticket_lines(self, session, sale, created_at):
        details = (
            session.query(SaleDetail, Product)
            .outerjoin(Product, Product.id == SaleDetail.product_id)
            .filter(SaleDetail.sale_id == sale.id)
            .order_by(SaleDetail.id)
            .all()
        )
        business_name = load_settings().get("business_name", "Apex POS")
        lines = [
            business_name,
            f"Folio: {self._build_folio(sale.id)}",
            f"Fecha: {created_at.strftime('%d/%m/%Y')}",
            f"Hora: {created_at.strftime('%H:%M:%S')}",
            f"Cajero: {sale.user_name}",
            "",
            "Productos:",
        ]
        for detail, product in details:
            name = product.nombre if product else f"Producto {detail.product_id}"
            code = product.codigo if product else str(detail.product_id)
            lines.append(
                f"- {code} {name} x{detail.quantity:g} {detail.unit_name} "
                f"${detail.unit_price:.2f} Descuento: ${detail.discount:.2f} IVA: ${detail.iva:.2f}"
            )
        lines.extend([
            "",
            f"Subtotal: ${sale.subtotal:.2f}",
            f"Descuento: ${sale.discount:.2f}",
            f"IVA: ${sale.iva:.2f}",
            f"Total: ${sale.total:.2f}",
            f"Método de pago: {sale.payment_method}",
            f"Importe recibido: ${sale.amount_received:.2f}",
            f"Cambio: ${sale.change:.2f}",
        ])
        return lines

from config.settings import load_settings


class TaxService:
    def get_configuration(self):
        settings = load_settings()
        return {
            "enabled": bool(settings.get("iva_enabled", False)),
            "rate": float(settings.get("iva_rate", 16.0) or 0.0),
        }

    def normalize_discount_type(self, discount_type):
        normalized = str(discount_type or "fixed").strip().lower()
        mapping = {
            "fixed": "fixed",
            "fijo": "fixed",
            "amount": "fixed",
            "importe": "fixed",
            "percentage": "percentage",
            "porcentaje": "percentage",
            "percent": "percentage",
        }
        if normalized not in mapping:
            raise ValueError("Tipo de descuento inválido")
        return mapping[normalized]

    def calculate_line(self, unit_price, quantity, discount=0.0, tax_exempt=False):
        gross = round(float(unit_price) * float(quantity), 2)
        discount = round(float(discount), 2)
        net = max(round(gross - discount, 2), 0.0)
        configuration = self.get_configuration()
        rate = configuration["rate"] if configuration["enabled"] and not tax_exempt else 0.0
        tax = round(net * rate / 100, 2)
        return {
            "gross": gross,
            "discount": discount,
            "net": net,
            "iva_rate": rate,
            "iva": tax,
            "total": round(net + tax, 2),
        }

    def calculate_sale(self, lines, discount=0.0, discount_type="fixed"):
        gross_subtotal = round(sum(float(line["unit_price"]) * float(line["quantity"]) for line in lines), 2)
        discount_type = self.normalize_discount_type(discount_type)
        discount = round(float(discount), 2)

        if discount < 0:
            raise ValueError("El descuento no puede ser negativo")
        if discount_type == "percentage":
            if discount > 100:
                raise ValueError("El descuento porcentual no puede superar 100%")
            total_discount = round(gross_subtotal * (discount / 100), 2)
        else:
            if discount > gross_subtotal:
                raise ValueError("El descuento fijo no puede superar el importe aplicable")
            total_discount = discount

        remaining_discount = total_discount
        calculated = []
        for index, line in enumerate(lines):
            gross = round(float(line["unit_price"]) * float(line["quantity"]), 2)
            if gross_subtotal <= 0:
                line_discount = 0.0
            elif index == len(lines) - 1:
                line_discount = round(remaining_discount, 2)
            else:
                line_discount = round((gross / gross_subtotal) * total_discount, 2)
                if line_discount > remaining_discount:
                    line_discount = round(remaining_discount, 2)
            remaining_discount = round(remaining_discount - line_discount, 2)
            values = self.calculate_line(
                line["unit_price"], line["quantity"], line_discount, line.get("tax_exempt", False)
            )
            values.update(line)
            values["discount"] = line_discount
            values["discount_type"] = discount_type
            calculated.append(values)

        net_subtotal = round(gross_subtotal - total_discount, 2)
        iva = round(sum(item["iva"] for item in calculated), 2)
        return {
            "subtotal": gross_subtotal,
            "discount": total_discount,
            "discount_type": discount_type,
            "taxable_subtotal": net_subtotal,
            "iva": iva,
            "total": round(net_subtotal + iva, 2),
            "lines": calculated,
        }
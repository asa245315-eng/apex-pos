import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import load_settings, save_settings
from services.tax_service import TaxService


class TaxServiceTests(unittest.TestCase):
    def setUp(self):
        self.original = load_settings()

    def tearDown(self):
        save_settings(self.original)

    def test_enabled_tax_and_quantity(self):
        settings = load_settings()
        settings.update({"iva_enabled": True, "iva_rate": 16})
        save_settings(settings)
        result = TaxService().calculate_sale([{"unit_price": 100, "quantity": 2}], 0)
        self.assertEqual(result["subtotal"], 200)
        self.assertEqual(result["iva"], 32)
        self.assertEqual(result["total"], 232)

    def test_disabled_tax_and_mixed_exemption(self):
        settings = load_settings()
        settings.update({"iva_enabled": True, "iva_rate": 16})
        save_settings(settings)
        result = TaxService().calculate_sale([
            {"unit_price": 100, "quantity": 1},
            {"unit_price": 100, "quantity": 1, "tax_exempt": True},
        ], 10)
        self.assertEqual(result["subtotal"], 200)
        self.assertEqual(result["iva"], 15.2)
        self.assertEqual(result["total"], 205.2)

        settings["iva_enabled"] = False
        save_settings(settings)
        disabled = TaxService().calculate_sale([{"unit_price": 100, "quantity": 1}], 0)
        self.assertEqual(disabled["iva"], 0)
        self.assertEqual(disabled["total"], 100)

    def test_percentage_discount_applies_before_tax(self):
        settings = load_settings()
        settings.update({"iva_enabled": True, "iva_rate": 16})
        save_settings(settings)

        result = TaxService().calculate_sale([{"unit_price": 100, "quantity": 1}], 10, "percentage")

        self.assertEqual(result["subtotal"], 100)
        self.assertEqual(result["discount"], 10)
        self.assertEqual(result["iva"], 14.4)
        self.assertEqual(result["total"], 104.4)

    def test_fixed_discount_applies_before_tax(self):
        settings = load_settings()
        settings.update({"iva_enabled": True, "iva_rate": 16})
        save_settings(settings)

        result = TaxService().calculate_sale([{"unit_price": 100, "quantity": 1}], 15, "fixed")

        self.assertEqual(result["subtotal"], 100)
        self.assertEqual(result["discount"], 15)
        self.assertEqual(result["iva"], 13.6)
        self.assertEqual(result["total"], 98.6)

    def test_invalid_percentage_discount_is_rejected(self):
        settings = load_settings()
        settings.update({"iva_enabled": True, "iva_rate": 16})
        save_settings(settings)

        with self.assertRaises(ValueError):
            TaxService().calculate_sale([{"unit_price": 100, "quantity": 1}], 120, "percentage")


if __name__ == "__main__":
    unittest.main()

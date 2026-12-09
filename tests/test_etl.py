import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etl import clean_row, parse_amount, parse_date, run_etl


class EtlTest(unittest.TestCase):
    def test_parsers(self):
        self.assertEqual(parse_date("08/01/2027"), "2027-01-08")
        self.assertEqual(parse_amount("129,90 €"), 129.90)

    def test_clean_row_normalizes_values(self):
        row = clean_row({
            "customer_id": "1", "full_name": "  alice martin ",
            "email": "ALICE@example.com", "signup_date": "05/01/2027",
            "city": " paris ", "total_spent": "10,50 €",
        })
        self.assertEqual(row["full_name"], "Alice Martin")
        self.assertEqual(row["email"], "alice@example.com")

    def test_sample_pipeline(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "customers.db"
            report = run_etl(root / "data" / "raw_customers.csv", db)
            self.assertEqual(report["lignes_lues"], 10)
            self.assertEqual(report["lignes_valides"], 5)
            self.assertEqual(report["lignes_rejetees"], 5)
            with sqlite3.connect(db) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM clean_customers").fetchone()[0], 5)


if __name__ == "__main__":
    unittest.main()

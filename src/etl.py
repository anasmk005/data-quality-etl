"""Pipeline ETL de nettoyage CSV vers SQLite avec rapport qualité."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def parse_date(value: str) -> str:
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError("date invalide")


def parse_amount(value: str) -> float:
    cleaned = value.strip().replace("€", "").replace(" ", "").replace(",", ".")
    amount = float(cleaned)
    if amount < 0:
        raise ValueError("montant négatif")
    return round(amount, 2)


def clean_row(row: dict[str, str]) -> dict:
    name = " ".join((row.get("full_name") or "").split()).title()
    email = (row.get("email") or "").strip().lower()
    city = " ".join((row.get("city") or "").split()).title()
    if not name:
        raise ValueError("nom manquant")
    if not EMAIL_RE.match(email):
        raise ValueError("e-mail invalide")
    if not city:
        raise ValueError("ville manquante")
    return {
        "customer_id": int(row["customer_id"]),
        "full_name": name,
        "email": email,
        "signup_date": parse_date(row.get("signup_date") or ""),
        "city": city,
        "total_spent": parse_amount(row.get("total_spent") or ""),
    }


def run_etl(input_path: Path, db_path: Path) -> dict:
    with input_path.open(newline="", encoding="utf-8") as handle:
        raw_rows = list(csv.DictReader(handle))

    clean_rows: list[dict] = []
    rejected: list[tuple[int, str, str]] = []
    seen_emails: set[str] = set()
    reasons: Counter[str] = Counter()

    for line_number, row in enumerate(raw_rows, start=2):
        try:
            cleaned = clean_row(row)
            if cleaned["email"] in seen_emails:
                raise ValueError("doublon e-mail")
            seen_emails.add(cleaned["email"])
            clean_rows.append(cleaned)
        except (ValueError, TypeError) as exc:
            reason = str(exc)
            reasons[reason] += 1
            rejected.append((line_number, reason, json.dumps(row, ensure_ascii=False)))

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as connection:
        connection.executescript(
            """
            DROP TABLE IF EXISTS clean_customers;
            DROP TABLE IF EXISTS rejected_rows;
            CREATE TABLE clean_customers (
                customer_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                signup_date TEXT NOT NULL,
                city TEXT NOT NULL,
                total_spent REAL NOT NULL
            );
            CREATE TABLE rejected_rows (
                line_number INTEGER NOT NULL,
                reason TEXT NOT NULL,
                raw_json TEXT NOT NULL
            );
            """
        )
        connection.executemany(
            "INSERT INTO clean_customers VALUES (:customer_id,:full_name,:email,:signup_date,:city,:total_spent)",
            clean_rows,
        )
        connection.executemany("INSERT INTO rejected_rows VALUES (?,?,?)", rejected)

    total = len(raw_rows)
    return {
        "lignes_lues": total,
        "lignes_valides": len(clean_rows),
        "lignes_rejetees": len(rejected),
        "taux_validite_pourcent": round(100 * len(clean_rows) / total, 2) if total else 0,
        "motifs_rejet": dict(reasons),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ETL qualité des données")
    parser.add_argument("--input", type=Path, default=Path("data/raw_customers.csv"))
    parser.add_argument("--db", type=Path, default=Path("build/customers.db"))
    parser.add_argument("--report", type=Path, default=Path("build/quality_report.json"))
    args = parser.parse_args()
    report = run_etl(args.input, args.db)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Base écrite dans {args.db}")
    print(f"Rapport écrit dans {args.report}")


if __name__ == "__main__":
    main()

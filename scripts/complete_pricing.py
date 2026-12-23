"""Lengkapi salinan daftar biaya dengan estimasi produk yang belum tercatat."""
import csv
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/biaya produk.csv"
OUTPUT = ROOT / "data/processed/biaya_produk_terlengkapi.csv"

# Biaya cetak mengikuti produk pembanding. Nilai ini perlu konfirmasi pemilik.
ADDITIONS = [
    ("Clover Story", "Die Cut", 1000, 6000),
    ("Fourever Die Cut", "Die Cut", 1000, 6000),
    ("Fourever UV", "Sticker Sheet", 8300, 20000),
]

def decimal_text(value):
    return format(value.normalize(), "f").replace(".", ",")

def main():
    with SOURCE.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    existing = {(r["Group"], r["Nama Produk"]) for r in rows}
    # Sisipkan sebelum baris kosong dan total lama agar format sumber tetap terbaca.
    index = next((i for i, r in enumerate(rows) if not r["Group"].strip()), len(rows))
    additions = []
    for name, subtype, print_cost, final_price in ADDITIONS:
        if ("Day6", name) in existing:
            continue
        production = Decimal(1500 + 1000 + print_cost)
        markup_price = production * Decimal("1.35")
        tax_price = markup_price * Decimal("1.10") + Decimal(700)
        row = dict.fromkeys(fields, "")
        row.update({
            "Group": "Day6", "Nama Produk": name, "Kategori": "Stiker",
            "Rilis": "Rilis", "Sub Kategori": subtype,
            "Biaya Desain": "1500", "Biaya Kemasan": "1000",
            "Biaya Cetak": str(print_cost), "Total Produksi": decimal_text(production),
            "Margin 35%": decimal_text(markup_price), "Biaya SDM": "700",
            "Pajak 10%": decimal_text(tax_price), "Harga Final": str(final_price),
        })
        additions.append(row)
    rows[index:index] = additions
    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(additions)} produk ditambahkan ke {OUTPUT}")

if __name__ == "__main__":
    main()

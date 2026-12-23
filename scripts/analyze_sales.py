"""Analisis ekspor Shopee. Hanya agregat tanpa identitas pembeli yang ditulis."""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "data/processed"
COLS = ["No. Pesanan", "Status Pesanan", "Waktu Pesanan Dibuat", "Nama Produk",
        "Nama Variasi", "Jumlah", "Returned quantity", "Harga Awal",
        "Harga Setelah Diskon", "Subtotal Pesanan", "Diskon Dari Penjual",
        "Diskon Dari Shopee", "Total Diskon", "Voucher Ditanggung Penjual",
        "Paket Diskon (Diskon dari Penjual)", "Total Pembayaran"]

def number(s):
    # Ekspor Indonesia memakai titik sebagai pemisah ribuan.
    return pd.to_numeric(s.astype(str).str.strip().str.replace(".", "", regex=False)
                         .str.replace(",", ".", regex=False), errors="raise")

def load():
    frames, coverage = [], []
    for path in sorted(RAW.glob("Order.all.*.xlsx")):
        period = re.search(r"Order\.all\.(\d{6})\d{2}_", path.name).group(1)
        part = pd.read_excel(path, usecols=COLS, dtype=str, keep_default_na=False)
        coverage.append((pd.to_datetime(period, format="%Y%m"), len(part)))
        if not part.empty:
            part["source"] = path.name
            frames.append(part)
    d = pd.concat(frames, ignore_index=True)
    for c in COLS[5:]:
        d[c] = number(d[c].replace("", "0"))
    d["date"] = pd.to_datetime(d["Waktu Pesanan Dibuat"], errors="raise")
    d["month"] = d["date"].dt.to_period("M").astype(str)
    d["product"] = d["Nama Produk"].str.strip()
    d["variant"] = d["Nama Variasi"].str.strip()
    return d, pd.DataFrame(coverage, columns=["month", "lines"])

def main():
    d, coverage = load()
    # Baris merupakan item. Total pembayaran dan voucher dapat berulang per pesanan.
    conflicts = d.groupby("No. Pesanan")["Status Pesanan"].nunique().gt(1).sum()
    if conflicts:
        raise ValueError(f"{conflicts} pesanan memiliki status berbeda")
    completed = d[d["Status Pesanan"].eq("Selesai")].copy()
    completed["net_units"] = completed["Jumlah"] - completed["Returned quantity"]
    # Subtotal per item sebelum voucher/biaya tingkat pesanan, bukan pencairan bersih.
    monthly = d.groupby("month").agg(orders=("No. Pesanan", "nunique"))
    orders = completed.groupby("month").agg(
        completed_orders=("No. Pesanan", "nunique"), units=("net_units", "sum"),
        item_subtotal=("Subtotal Pesanan", "sum"))
    monthly = monthly.join(orders).fillna(0)
    monthly.index = pd.to_datetime(monthly.index)
    coverage["month"] = coverage["month"].dt.to_period("M").astype(str)
    coverage = coverage.set_index("month")
    monthly.index = monthly.index.to_period("M").astype(str)
    monthly = coverage.join(monthly).fillna(0).reset_index()
    monthly["cancelled_orders"] = monthly["orders"] - monthly["completed_orders"]
    monthly["year"] = monthly["month"].str[:4]
    product = completed.groupby(["product", "variant"], dropna=False).agg(
        orders=("No. Pesanan", "nunique"), units=("net_units", "sum"),
        item_subtotal=("Subtotal Pesanan", "sum")).reset_index()
    product = product.sort_values(["units", "item_subtotal"], ascending=False)
    OUT.mkdir(parents=True, exist_ok=True)
    monthly.to_csv(OUT / "monthly_sales.csv", index=False)
    product.to_csv(OUT / "product_variants.csv", index=False)
    print("PER TAHUN\n", monthly.groupby("year")[["orders","completed_orders","cancelled_orders","units","item_subtotal"]].sum().to_string())
    print("BULAN AKTIF\n", monthly[monthly.orders.gt(0)].to_string(index=False))
    print("PRODUK\n", completed.groupby("product").agg(orders=("No. Pesanan","nunique"), units=("net_units","sum"), subtotal=("Subtotal Pesanan","sum")).sort_values("units", ascending=False).head(20).to_string())
    print("VARIAN\n", product.head(15).to_string(index=False))
    print("STATUS\n", d.groupby("Status Pesanan").agg(orders=("No. Pesanan","nunique"), units=("Jumlah","sum"), subtotal=("Subtotal Pesanan","sum")).to_string())
    print("CHECK", "lines", len(d), "orders", d["No. Pesanan"].nunique(),
          "date", d.date.min(), d.date.max(), "returned", d["Returned quantity"].sum(),
          "subtotal mismatch", (d["Harga Setelah Diskon"] * d["Jumlah"] != d["Subtotal Pesanan"]).sum(),
          "files", len(coverage), "empty", coverage.lines.eq(0).sum())
    print("SELLER DISCOUNTS completed line", completed[["Diskon Dari Penjual","Diskon Dari Shopee","Total Diskon"]].sum().to_dict())
    print("ORDER VOUCHER completed", completed.drop_duplicates("No. Pesanan")["Voucher Ditanggung Penjual"].sum())
    by_order = completed.groupby("No. Pesanan").agg(
        subtotal=("Subtotal Pesanan", "sum"), units=("net_units", "sum"))
    print("ORDER DISTRIBUTION", by_order.describe().round(1).to_string())
    print("TOP ORDER SHARE", round(by_order.subtotal.max() / by_order.subtotal.sum() * 100, 1))
    print("PRODUCT TOTAL", len(product), "variants", completed["product"].nunique(), "products")

if __name__ == "__main__":
    main()

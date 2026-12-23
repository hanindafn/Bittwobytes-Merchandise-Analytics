"""Analisis pembelian ulang dan wilayah tanpa menulis identitas pembeli."""
from pathlib import Path
import pandas as pd
from analyze_sales import load, ROOT, OUT

def main():
    lines, _ = load()
    cols = ["No. Pesanan", "Username (Pembeli)", "Kota/Kabupaten", "Provinsi"]
    geo = pd.concat([
        pd.read_excel(f, usecols=cols, dtype=str, keep_default_na=False)
        for f in sorted((ROOT / "data/raw").glob("Order.all.*.xlsx"))
    ], ignore_index=True)
    for c in cols[1:]:
        geo[c] = geo[c].str.strip().str.upper()
    if (geo.groupby("No. Pesanan")[cols[1:]].nunique().gt(1).any(axis=1)).any():
        raise ValueError("Ada identitas atau wilayah berbeda dalam satu pesanan")
    orders = lines[lines["Status Pesanan"].eq("Selesai")].groupby("No. Pesanan").agg(
        date=("date", "min"), subtotal=("Subtotal Pesanan", "sum")).reset_index()
    orders = orders.merge(geo.drop_duplicates("No. Pesanan"), on="No. Pesanan", validate="one_to_one")
    orders = orders.sort_values(["date", "No. Pesanan"])
    known = orders["Username (Pembeli)"].ne("")
    orders["repeat_order"] = False
    orders.loc[known, "repeat_order"] = orders.loc[known].duplicated("Username (Pembeli)")
    frequencies = orders.loc[known, "Username (Pembeli)"].value_counts()
    print("Pesanan selesai", len(orders), "akun", len(frequencies),
          "akun berulang", frequencies.gt(1).sum(), "pesanan ulang", orders.repeat_order.sum())
    print("Distribusi frekuensi akun", frequencies.value_counts().sort_index().to_dict())
    orders["buyer"] = orders["Username (Pembeli)"].replace("", pd.NA)
    OUT.mkdir(parents=True, exist_ok=True)
    # ID lokal mengikuti urutan pembelian pertama. Identitas asli tidak diekspor.
    buyers = orders.dropna(subset=["buyer"]).groupby("buyer").agg(
        first_order=("date", "min"), last_order=("date", "max"),
        orders=("No. Pesanan", "nunique"), subtotal=("subtotal", "sum"))
    buyers = buyers.sort_values(["first_order", "last_order"]).reset_index(drop=True)
    buyers.insert(0, "buyer_id", [f"B{i:04d}" for i in range(1, len(buyers) + 1)])
    buyers["repeat_buyer"] = buyers["orders"].gt(1)
    buyers.to_csv(OUT / "buyer_summary.csv", index=False)
    for level, field in [("city", "Kota/Kabupaten"), ("province", "Provinsi")]:
        result = orders.groupby(field, dropna=False).agg(
            orders=("No. Pesanan", "nunique"), buyers=("buyer", "nunique"),
            repeat_orders=("repeat_order", "sum"), subtotal=("subtotal", "sum"))
        result = result.sort_values("orders", ascending=False)
        result.to_csv(OUT / f"sales_by_{level}.csv")
        print(level, "\n", result.head(10).to_string())

if __name__ == "__main__":
    main()

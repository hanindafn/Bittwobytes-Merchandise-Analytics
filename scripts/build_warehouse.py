"""Bangun warehouse CSV dari ekspor Shopee. Jalankan dari direktori mana pun."""
from pathlib import Path
import re
import warnings
import pandas as pd
from analyze_sales import load, ROOT

warnings.filterwarnings("ignore", message="Workbook contains no default style")
OUT = ROOT / "data/warehouse"
RAW = ROOT / "data/raw"

def text(v):
    return "" if pd.isna(v) else str(v).strip()

def num(v):
    s = text(v)
    if s in ("", "-", "nan"):
        return None
    return float(s.replace(".", "").replace(",", "."))

def name(v):
    return re.sub(r"\s+", " ", re.sub(r"^BITTWOBYTES\s*-\s*", "", text(v).upper())).strip()

def save(d, filename):
    d.to_csv(OUT / filename, index=False)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines, coverage = load()
    cols = ["No. Pesanan", "Username (Pembeli)", "Kota/Kabupaten", "Provinsi"]
    geo = pd.concat([pd.read_excel(f, usecols=cols, dtype=str, keep_default_na=False)
                     for f in sorted(RAW.glob("Order.all.*.xlsx"))], ignore_index=True)
    geo = geo.drop_duplicates("No. Pesanan")
    lines = lines.merge(geo, on="No. Pesanan", validate="many_to_one")
    lines = lines.sort_values(["date", "No. Pesanan"], kind="stable").reset_index(drop=True)
    lines["product_name"] = lines["product"].map(name)
    lines["variant_name"] = lines["variant"].map(text).str.upper()
    parents, variants = [], []
    metrics = {
        "Total Penjualan (Pesanan Dibuat) (IDR)": "sales_created",
        "Penjualan (Pesanan Siap Dikirim) (IDR)": "sales_ready",
        "Jumlah Produk Dilihat": "views", "Produk Diklik": "clicks",
        "Pesanan Dibuat": "orders_created", "Pesanan Siap Dikirim": "orders_ready",
        "Produk (Pesanan Dibuat)": "units_created", "Produk (Pesanan Siap Dikirim)": "units_ready",
        "Pengunjung Produk (Kunjungan)": "visits",
        "Produk Unik Dilihat": "unique_products_viewed",
        "Produk Unik Diklik": "unique_products_clicked",
        "Klik Pencarian": "search_clicks", "Suka": "likes",
        "Pengunjung Produk (Menambahkan Produk ke Keranjang)": "cart_visitors",
        "Dimasukkan ke Keranjang (Produk)": "cart_units"}
    for f in sorted(RAW.glob("parentskudetail.*.xlsx")):
        month = re.search(r"(\d{6})\d{2}_", f.name).group(1)
        book = pd.ExcelFile(f)
        for sheet in book.sheet_names:
            d = pd.read_excel(book, sheet_name=sheet, dtype=str, keep_default_na=False)
            for _, r in d.iterrows():
                if not text(r.get("Kode Produk")) or not text(r.get("Produk")):
                    continue
                p = name(r["Produk"])
                code = text(r.get("Kode Variasi"))
                is_variant = code not in ("", "-", "nan")
                row = {"month": month[:4]+"-"+month[4:], "product_name": p,
                       "shopee_product_code": text(r["Kode Produk"]),
                       "source_sheet": sheet}
                for src, dst in metrics.items():
                    row[dst] = num(r.get(src))
                if is_variant:
                    row.update(variant_name=text(r.get("Nama Variasi")).upper(), shopee_variant_code=code)
                    variants.append(row)
                else:
                    parents.append(row)
    p = pd.DataFrame(parents).drop_duplicates(["month", "shopee_product_code"])
    v = pd.DataFrame(variants).drop_duplicates(["month", "shopee_product_code", "shopee_variant_code"])
    # Nama listing dipakai untuk mencocokkan fakta order yang tidak memiliki kode SKU.
    pnames = sorted(set(lines.product_name) | set(p.product_name) | set(v.product_name))
    pk = {n: i for i, n in enumerate(pnames, 1)}
    codes = pd.concat([p, v]).groupby("product_name")["shopee_product_code"].agg(lambda x: "|".join(sorted(set(x))))
    dimp = pd.DataFrame({"product_key": list(pk.values()), "product_name": pnames})
    dimp["shopee_product_code"] = dimp.product_name.map(codes).fillna("")
    save(dimp, "dim_product.csv")
    pairs = sorted(set(zip(lines.product_name, lines.variant_name)) |
                   set(zip(v.product_name, v.variant_name)))
    vk = {pair: i for i, pair in enumerate(pairs, 1)}
    dv = pd.DataFrame([{"variant_key": k, "product_key": pk[a], "variant_name": b}
                       for (a, b), k in vk.items()])
    save(dv, "dim_variant.csv")
    def attach_product(d):
        d["product_key"] = d.product_name.map(pk)
        return d.drop(columns="product_name")
    p = attach_product(p)
    v["variant_key"] = [vk[(a,b)] for a,b in zip(v.product_name,v.variant_name)]
    v = attach_product(v).drop(columns="variant_name")
    save(p, "fact_product_month.csv")
    save(v, "fact_variant_month.csv")
    buyer_names = sorted(set(lines["Username (Pembeli)"].map(text).str.lower()) - {""})
    bk = {b:i for i,b in enumerate(buyer_names, 1)}
    save(pd.DataFrame({"buyer_key": list(bk.values())}), "dim_buyer.csv")
    locations = sorted(set(zip(lines["Kota/Kabupaten"].map(text).str.upper(),
                               lines["Provinsi"].map(text).str.upper())))
    lk = {loc:i for i,loc in enumerate(locations, 1)}
    save(pd.DataFrame([{"location_key":k,"city":a,"province":b} for (a,b),k in lk.items()]), "dim_location.csv")
    dates = pd.date_range("2024-01-01", "2026-12-31")
    save(pd.DataFrame({"date_key": dates.strftime("%Y%m%d"), "date": dates.date,
                       "year": dates.year, "month": dates.month, "day": dates.day}), "dim_date.csv")
    order_keys = {o:i for i,o in enumerate(lines["No. Pesanan"].drop_duplicates(),1)}
    fact = pd.DataFrame({
        "order_key": lines["No. Pesanan"].map(order_keys),
        "date_key": lines.date.dt.strftime("%Y%m%d"),
        "buyer_key": lines["Username (Pembeli)"].map(lambda x: bk.get(text(x).lower())),
        "location_key": [lk[(text(a).upper(),text(b).upper())] for a,b in zip(lines["Kota/Kabupaten"],lines["Provinsi"])],
        "product_key": lines.product_name.map(pk),
        "variant_key": [vk[(a,b)] for a,b in zip(lines.product_name,lines.variant_name)],
        "status": lines["Status Pesanan"], "quantity": lines["Jumlah"],
        "returned_quantity": lines["Returned quantity"], "unit_price": lines["Harga Setelah Diskon"],
        "item_subtotal": lines["Subtotal Pesanan"]})
    fact.insert(1, "line_number", fact.groupby("order_key").cumcount()+1)
    save(fact, "fact_order_line.csv")
    # Trafik harian toko dan produk adalah dua sumber terpisah.
    daily, hourly = [], []
    for f in sorted(RAW.glob("productoverview*.xlsx")):
        d = pd.read_excel(f, dtype=str, keep_default_na=False)
        for _, r in d.iterrows():
            raw_date = text(r.get("Tanggal"))
            is_hourly = bool(re.search(r"\d{2}:\d{2}", raw_date))
            dt = pd.to_datetime(raw_date, format="%d-%m-%Y %H:%M" if is_hourly else "%d-%m-%Y", errors="coerce")
            if pd.isna(dt): continue
            record = {"date_key":dt.strftime("%Y%m%d"), "visits":num(r.get("Pengunjung Produk (Kunjungan)")),
                          "page_views":num(r.get("Halaman Produk Dilihat")),
                          "products_visited":num(r.get("Produk Dikunjungi")),
                          "visitors_without_purchase":num(r.get("Pengunjung Melihat Tanpa Membeli")),
                          "click_search":num(r.get("Klik Pencarian")),
                          "likes":num(r.get("Suka")),
                          "cart_visitors":num(r.get("Pengunjung Produk (Menambahkan Produk ke Keranjang)")),
                          "cart_units":num(r.get("Dimasukkan ke Keranjang (Produk)")),
                          "sales_created":num(r.get("Total Penjualan (Pesanan Dibuat) (IDR)")),
                          "sales_ready":num(r.get("Penjualan (Pesanan Siap Dikirim) (IDR)"))}
            if is_hourly:
                record["timestamp"] = dt.isoformat()
                hourly.append(record)
            else:
                daily.append(record)
    save(pd.DataFrame(daily).drop_duplicates("date_key"), "fact_store_traffic_day.csv")
    save(pd.DataFrame(hourly).drop_duplicates("timestamp"), "fact_store_traffic_hour.csv")
    stats = []
    for f in sorted(RAW.glob("*shop-stats*.xlsx")):
        for sheet, d in pd.read_excel(f, sheet_name=None, dtype=str, keep_default_na=False).items():
            for _, r in d.iterrows():
                dt = pd.to_datetime(r.get("Tanggal"), format="%d-%m-%Y", errors="coerce")
                if pd.isna(dt): continue
                stats.append({"month_key":dt.strftime("%Y-%m"), "order_basis":sheet,
                              "sales":num(r.get("Total Penjualan (IDR)")),
                              "orders":num(r.get("Total Pesanan")),
                              "clicks":num(r.get("Produk Diklik")), "visitors":num(r.get("Total Pengunjung")),
                              "cancelled_orders":num(r.get("Pesanan Dibatalkan")),
                              "returned_orders":num(r.get("Pesanan Dikembalikan"))})
    save(pd.DataFrame(stats).drop_duplicates(["month_key","order_basis"]), "fact_shop_stats_month.csv")
    months = pd.period_range("2024-01", "2026-12", freq="M")
    save(pd.DataFrame({"month_key":months.astype(str), "year":months.year, "month":months.month}), "dim_month.csv")
    costs = pd.read_csv(ROOT / "data/processed/biaya_produk_terlengkapi.csv", dtype=str, keep_default_na=False)
    costs = costs[costs["Group"].str.strip().ne("")].copy().reset_index(drop=True)
    costs.insert(0, "cost_key", range(1, len(costs)+1))
    costs["cost_basis"] = ["estimate" if (g,n) in {("Day6","Clover Story"),("Day6","Fourever Die Cut"),("Day6","Fourever UV")} else "source"
                           for g,n in zip(costs["Group"],costs["Nama Produk"])]
    save(costs, "product_cost_reference.csv")
    save(coverage, "source_order_coverage.csv")
    print("Order lines", len(fact), "products", len(dimp), "variants", len(dv),
          "product months", len(p), "variant months", len(v), "traffic days", len(daily), "shop stats rows", len(stats))

if __name__ == "__main__":
    main()

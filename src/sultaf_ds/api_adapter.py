"""Adapter data API Full-stack (Express + Prisma) -> tabel DS. Hanya fungsi murni; tidak memanggil jaringan.

Bentuk masukan mengikuti respons asli ``asah_api`` (commit 49a68d6): ``GET /api/barang``, ``GET /api/pesanan``,
``GET /api/barang-masuk``. Pemanggil yang mengambil JSON-nya (dengan token read-only dari environment).

Aturan yang sengaja ketat, karena salah di sini menghasilkan angka yang diam-diam keliru:

* Satuan hanya dikonversi bila ada di ``SATUAN_KE_BAKU`` (kg->g, l->ml, ...). Satuan lain (pcs, pak, ikat) dan
  lintas dimensi (telur kg->butir) TIDAK ditebak: kuantitas dan harga per satuan baku dikosongkan. Supervisor menolak
  tebakan konversi telur kg->butir dan roti pita pak->lembar. Pengeluaran rupiah tetap dihitung karena memakai
  jumlah x harga dalam satuan yang sama dengan backend (sama dengan ``total_biaya`` backend).
* API mengubah harga kosong (NULL) menjadi ``0`` pada ``barang-masuk``. Di sini harga 0 = TIDAK DIKETAHUI
  (bukan Rp0), sama dengan aturan ``kpi.validasi_item``.
* Pengeluaran aktual hanya berasal dari ``barang-masuk`` (Restock). ``pesanan`` tidak punya harga, dan
  ``barang-masuk`` tidak punya tautan ke item pesanan (``id_pesanan`` selalu null), jadi persentase pemenuhan
  dan urgensi TIDAK bisa dihitung dari API saat ini. Lihat ``GAP_SKEMA`` dan ``docs/integrasi.md``.
"""

from __future__ import annotations

import re

import pandas as pd

SATUAN_KE_BAKU: dict[str, tuple[str, float]] = {
    "g": ("g", 1.0), "gr": ("g", 1.0), "gram": ("g", 1.0), "kg": ("g", 1000.0), "kilogram": ("g", 1000.0),
    "ml": ("ml", 1.0), "l": ("ml", 1000.0), "lt": ("ml", 1000.0), "liter": ("ml", 1000.0),
    "butir": ("butir", 1.0), "lembar": ("lembar", 1.0),
}

GAP_SKEMA = [
    {"kebutuhan_ds": "Urgensi permintaan (normal/urgent)", "ada_di_api": False,
     "usulan": "Kolom PesananBelanja.urgent (boolean) atau PesananItem.urgensi"},
    {"kebutuhan_ds": "Harga estimasi/penawaran per item pesanan", "ada_di_api": False,
     "usulan": "Tidak wajib untuk DS; harga aktual cukup dari Restock. Bila ditambah, beri nama estimasi agar tidak tertukar"},
    {"kebutuhan_ds": "Tautan pembelian ke item pesanan", "ada_di_api": False,
     "usulan": "RestockItem.pesananItemId (nullable) agar kuantitas diminta vs dibeli bisa dihitung"},
    {"kebutuhan_ds": "Status pemenuhan per item (penuh/sebagian/gagal) dan alasan", "ada_di_api": False,
     "usulan": "Turun dari tautan di atas: dibeli = jumlah RestockItem; alasan gagal = catatan checklist"},
    {"kebutuhan_ds": "Waktu permintaan (jam)", "ada_di_api": False,
     "usulan": "Kirim createdAt penuh; API kini hanya mengirim tanggal (YYYY-MM-DD)"},
    {"kebutuhan_ds": "Harga kosong dibedakan dari Rp0", "ada_di_api": False,
     "usulan": "Kirim harga_dibayar: null bila belum dicatat, bukan 0"},
    {"kebutuhan_ds": "ID bahan yang sama dengan katalog DS (B001...)", "ada_di_api": False,
     "usulan": "Pemetaan lewat nama bahan; atau tambah kolom kodeBahan pada BahanBaku"},
]


def _norm(teks: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(teks).lower()).strip()


def peta_bahan(barang: list[dict], katalog: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per barang API: satuan baku, faktor konversi, dan id bahan DS (None bila tak cocok).

    Pencocokan memakai nama bahan atau alias di katalog DS setelah normalisasi huruf kecil/tanda baca.
    Bukan pencocokan fuzzy: nama yang berbeda ejaan tidak dipaksa cocok.
    """
    indeks: dict[str, str] = {}
    satuan_katalog = katalog.set_index("id_bahan")["satuan_baku"].to_dict()
    for _, k in katalog.iterrows():
        indeks.setdefault(_norm(k["nama_bahan"]), k["id_bahan"])
        for alias in str(k.get("alias_nama") or "").split("|"):
            if alias.strip():
                indeks.setdefault(_norm(alias), k["id_bahan"])
    baris = []
    for b in barang:
        satuan = str(b.get("satuan", "")).strip().lower()
        baku, faktor = SATUAN_KE_BAKU.get(satuan, (None, None))
        ds = indeks.get(_norm(b["nama"]))
        baris.append({"id_barang_api": b["id"], "nama_api": b["nama"], "satuan_api": satuan,
                      "satuan_baku": baku, "faktor_ke_baku": faktor, "id_bahan_ds": ds,
                      "satuan_baku_katalog": satuan_katalog.get(ds)})
    return pd.DataFrame(baris, columns=["id_barang_api", "nama_api", "satuan_api", "satuan_baku", "faktor_ke_baku",
                                        "id_bahan_ds", "satuan_baku_katalog"])


def _alasan_tolak(peta_row) -> str | None:
    if peta_row is None:
        return "barang tidak ada di daftar /barang"
    if pd.isna(peta_row["id_bahan_ds"]):
        return "nama bahan tidak ada di katalog DS"
    if pd.isna(peta_row["satuan_baku"]):
        return f"satuan '{peta_row['satuan_api']}' tidak punya konversi baku yang sah"
    if peta_row["satuan_baku"] != peta_row["satuan_baku_katalog"]:
        return (f"satuan API '{peta_row['satuan_api']}' menjadi {peta_row['satuan_baku']}, tetapi satuan baku katalog "
                f"{peta_row['satuan_baku_katalog']}; konversi massa<->butir tidak boleh ditebak")
    return None


def pembelian_dari_barang_masuk(barang_masuk: list[dict], peta: pd.DataFrame, label_data: str
                                ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Item ``barang-masuk`` -> (pembelian, ditolak). Satu baris per item pembelian.

    ``total_biaya_idr`` = jumlah x harga_dibayar (satuan backend); kosong bila harga 0/kosong. ``kuantitas_baku`` dan
    ``harga_per_satuan_baku`` hanya terisi bila satuannya sah dikonversi (``satuan_dipetakan``). Item ditolak hanya bila
    barangnya tidak ada di daftar ``/api/barang`` atau jumlahnya bukan angka > 0. ``label_data`` wajib diisi pemanggil.
    """
    if not label_data.strip():
        raise ValueError("label_data wajib diisi (asal data harus terlihat)")
    p = peta.set_index("id_barang_api")
    ok, tolak = [], []
    for masuk in barang_masuk:
        for n, it in enumerate(masuk.get("items", [])):
            ref = p.loc[it["id_barang"]] if it["id_barang"] in p.index else None
            jumlah = it.get("jumlah")
            baris_id = f"M{masuk['id']}-{n + 1}"
            if ref is None:
                tolak.append({"id_baris": baris_id, "id_barang_api": it["id_barang"],
                              "alasan": "barang tidak ada di daftar /api/barang"})
                continue
            if not (isinstance(jumlah, (int, float)) and jumlah > 0):
                tolak.append({"id_baris": baris_id, "id_barang_api": it["id_barang"], "alasan": "jumlah harus > 0"})
                continue
            alasan_satuan = _alasan_tolak(ref)
            sah = alasan_satuan is None
            harga_api = it.get("harga_dibayar")
            berharga = isinstance(harga_api, (int, float)) and harga_api > 0
            ok.append({
                "id_baris": baris_id, "tanggal": masuk["tanggal"], "id_toko_api": masuk["id_toko"],
                "nama_toko": masuk.get("nama_toko"),
                "id_bahan": None if pd.isna(ref["id_bahan_ds"]) else ref["id_bahan_ds"], "nama_api": ref["nama_api"],
                "satuan_api": ref["satuan_api"], "jumlah_api": jumlah, "harga_api": harga_api if berharga else None,
                "satuan_dipetakan": sah, "alasan_satuan": alasan_satuan,
                "kuantitas_baku": jumlah * ref["faktor_ke_baku"] if sah else None,
                "satuan_baku": ref["satuan_baku"] if sah else None,
                "harga_per_satuan_baku": harga_api / ref["faktor_ke_baku"] if sah and berharga else None,
                "total_biaya_idr": round(jumlah * harga_api, 2) if berharga else None,
                "label_data": label_data})
    kolom = ["id_baris", "tanggal", "id_toko_api", "nama_toko", "id_bahan", "nama_api", "satuan_api", "jumlah_api",
             "harga_api", "satuan_dipetakan", "alasan_satuan", "kuantitas_baku", "satuan_baku", "harga_per_satuan_baku",
             "total_biaya_idr", "label_data"]
    return (pd.DataFrame(ok, columns=kolom).assign(tanggal=lambda d: pd.to_datetime(d["tanggal"])),
            pd.DataFrame(tolak, columns=["id_baris", "id_barang_api", "alasan"]))


def ringkasan_pembelian(pembelian: pd.DataFrame) -> dict:
    """Nama kunci sama dengan ``kpi.ringkasan_pengeluaran`` agar angka bisa dibandingkan langsung. Pengeluaran = jumlah x harga
    tercatat; item tanpa harga tidak dihitung sebagai Rp0."""
    berharga = pembelian[pembelian["total_biaya_idr"].notna()]
    n, nh = len(pembelian), len(berharga)
    return {
        "total_pengeluaran_tercatat_idr": float(berharga["total_biaya_idr"].sum()) if nh else None,
        "item_terbeli": n, "item_terbeli_dengan_harga": nh, "item_terbeli_tanpa_harga": n - nh,
        "cakupan_harga_pct": round(100.0 * nh / n, 1) if n else None,
    }


def permintaan_dari_pesanan(pesanan: list[dict], peta: pd.DataFrame) -> pd.DataFrame:
    """Item ``flow/pesanan`` -> tabel permintaan. Tanpa status pemenuhan: API hanya tahu centang dan status pesanan.

    ``dicentang`` berarti staf logistik mencentang item di checklist; itu BUKAN bukti kuantitas yang dibeli.
    """
    p = peta.set_index("id_barang_api")
    baris = []
    for o in pesanan:
        for it in o.get("items", []):
            ref = p.loc[it["id_barang"]] if it["id_barang"] in p.index else None
            ok = _alasan_tolak(ref) is None
            baris.append({
                "request_item_id": f"P{o['id']}-B{it['id_barang']}", "tanggal": o["tanggal"],
                "id_bahan": ref["id_bahan_ds"] if ok else None, "nama_api": it.get("nama_barang"),
                "kuantitas_diminta_baku": it["jumlah"] * ref["faktor_ke_baku"] if ok else None,
                "satuan_baku": ref["satuan_baku"] if ok else None,
                "pesanan_selesai": o.get("status") == "completed", "dicentang": bool(it.get("is_checked")),
                "dapat_dipetakan": ok})
    return pd.DataFrame(baris, columns=["request_item_id", "tanggal", "id_bahan", "nama_api",
                                        "kuantitas_diminta_baku", "satuan_baku", "pesanan_selesai", "dicentang",
                                        "dapat_dipetakan"]).assign(tanggal=lambda d: pd.to_datetime(d["tanggal"]))


def _hitung(d: pd.DataFrame, kunci: str) -> pd.DataFrame:
    g = d.groupby(kunci, dropna=False)
    return pd.DataFrame({
        "total_pengeluaran_tercatat_idr": g["total_biaya_idr"].sum(min_count=1),
        "item_terbeli": g.size(),
        "item_tanpa_harga": g["total_biaya_idr"].apply(lambda s: int(s.isna().sum()))}).reset_index().assign(
        cakupan_harga_pct=lambda x: (100.0 * (x["item_terbeli"] - x["item_tanpa_harga"]) / x["item_terbeli"]).round(1))


def agregat_pembelian(pembelian: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Pengeluaran tercatat per bulan, toko, dan bahan. Item tanpa harga dihitung terpisah, bukan sebagai Rp0."""
    d = pembelian.assign(bulan=pembelian["tanggal"].dt.strftime("%Y-%m"))
    return {"per_bulan": _hitung(d, "bulan"), "per_toko": _hitung(d, "nama_toko"), "per_bahan": _hitung(d, "nama_api")}

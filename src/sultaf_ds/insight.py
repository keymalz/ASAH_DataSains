"""Mesin insight deterministik untuk dashboard (BI-04).

Setiap insight punya lima bagian tetap: pertanyaan bisnis, bukti (angka dari ``kpi``/``keputusan``),
interpretasi, rekomendasi, dan batasan. Semua teks dihasilkan dari aturan dan ambang yang tertulis di
bawah, bukan dari model bahasa. Insight yang buktinya kurang (sampel kecil, data kosong) mengatakan
itu terang-terangan dan tidak memberi rekomendasi.

Tidak ada klaim penghematan, waktu yang terpangkas, atau nol stok habis di sini; yang disajikan hanya
apa yang terlihat di data yang sedang difilter, beserta labelnya (simulasi / lapangan).
"""

from __future__ import annotations

import datetime as dt

import pandas as pd

from . import keputusan, kpi
from .forecasting import NAMA_PREDIKTOR

MIN_ITEM_BAHAN = 8        # item selesai minimum agar persentase satu bahan dianggap berarti
MIN_ITEM_BANDING = 30     # item selesai minimum per kelompok untuk membandingkan urgent vs normal
AMBANG_SELISIH_PP = 5.0   # selisih persentase poin yang dianggap layak dicatat
AMBANG_KONSENTRASI = 40.0  # porsi kategori (persen) yang dianggap terkonsentrasi
TOP = 3


def _rp(v: float) -> str:
    return "Rp" + f"{v:,.0f}".replace(",", ".")


def _pct(v: float) -> str:
    return f"{v:.1f}%".replace(".", ",")


def _insight(id_: str, pertanyaan: str, bukti: list[str], interpretasi: str, rekomendasi: list[str],
             batasan: list[str], cukup: bool, label: str) -> dict:
    return {"id": id_, "pertanyaan": pertanyaan, "bukti": bukti, "interpretasi": interpretasi,
            "rekomendasi": rekomendasi if cukup else [], "batasan": batasan, "bukti_cukup": cukup, "label": label}


def _kurang(id_: str, pertanyaan: str, alasan: str, label: str) -> dict:
    return _insight(id_, pertanyaan, [], alasan, [], ["Belum ada cukup data pada filter ini."], False, label)


def pengeluaran(items: pd.DataFrame, label: str) -> dict:
    q = "Ke mana pengeluaran tercatat paling banyak mengalir?"
    k = keputusan.konsentrasi_pengeluaran(items)
    k = k.dropna(subset=["total_pengeluaran_tercatat_idr"]) if len(k) else k
    if k.empty:
        return _kurang("pengeluaran", q, "Belum ada pembelian berharga pada filter ini, jadi pengeluaran belum bisa dibaca.", label)
    atas = k.iloc[0]
    r = kpi.ringkasan_pengeluaran(items)
    bukti = [f"Kategori terbesar: {atas['kategori']} dengan {_rp(atas['total_pengeluaran_tercatat_idr'])} "
             f"({_pct(atas['porsi_dari_total_tercatat_pct'])} dari total tercatat {_rp(r['total_pengeluaran_tercatat_idr'])}).",
             f"Cakupan harga {_pct(r['cakupan_harga_pct'])}: {r['item_terbeli_dengan_harga']} dari {r['item_terbeli']} item terbeli punya harga."]
    terkonsentrasi = atas["porsi_dari_total_tercatat_pct"] >= AMBANG_KONSENTRASI
    interp = (f"Pengeluaran tercatat terkonsentrasi di {atas['kategori']} (porsi di atas {AMBANG_KONSENTRASI:.0f}%)."
              if terkonsentrasi else "Pengeluaran tercatat tersebar; tidak ada satu kategori yang melewati "
                                     f"{AMBANG_KONSENTRASI:.0f}% dari total.")
    rek = [f"Periksa nota {atas['kategori']} lebih dulu, mulai dari bahan dengan pengeluaran terbesar."]
    batas = ["Angka adalah harga aktual yang tercatat, bukan harga penawaran dan bukan total belanja sebenarnya."]
    if r["item_terbeli_tanpa_harga"]:
        rek.insert(0, f"Lengkapi harga {r['item_terbeli_tanpa_harga']} item terbeli yang belum tercatat.")
        batas.append("Item tanpa harga tidak dihitung sebagai Rp0, jadi total adalah batas bawah.")
    return _insight("pengeluaran", q, bukti, interp, rek, batas, True, label)


def pemenuhan(items: pd.DataFrame, label: str) -> dict:
    q = "Bahan apa yang paling sering tidak terpenuhi saat belanja?"
    r = kpi.ringkasan_pengeluaran(items) if len(items) else None
    if r is None or not r["item_selesai"]:
        return _kurang("pemenuhan", q, "Belum ada item yang selesai diproses pada filter ini.", label)
    daftar = keputusan.sering_tidak_terpenuhi(items)
    bukti = [f"Dari {r['item_selesai']} item selesai: {_pct(r['pct_terpenuhi_penuh'])} terpenuhi penuh, "
             f"{_pct(r['pct_terbeli_sebagian'])} sebagian, {_pct(r['pct_gagal'])} gagal."]
    layak = daftar[daftar["item_selesai"] >= MIN_ITEM_BAHAN].head(TOP) if len(daftar) else daftar
    if layak.empty:
        return _insight("pemenuhan", q, bukti,
                        f"Tidak ada bahan dengan minimal {MIN_ITEM_BAHAN} item selesai yang pernah tidak terpenuhi; "
                        "persentase dari sampel sekecil itu mudah menyesatkan, jadi tidak dibuat peringkat.",
                        [], ["Peringkat hanya dibuat untuk bahan dengan sampel cukup."], False, label)
    for _, b in layak.iterrows():
        bukti.append(f"{b['nama_bahan']}: {int(b['kejadian'])} kejadian dari {int(b['item_selesai'])} item "
                     f"({_pct(b['pct_tidak_terpenuhi_penuh'])}; {int(b['item_sebagian'])} sebagian, {int(b['item_gagal'])} gagal).")
    nama = ", ".join(layak["nama_bahan"])
    return _insight("pemenuhan", q, bukti,
                    f"Ketidakterpenuhan paling sering terjadi pada {nama} (diurutkan dari jumlah kejadian).",
                    [f"Cek ketersediaan {nama} lebih awal dan siapkan toko cadangan sebelum jam belanja."],
                    [f"Hanya bahan dengan minimal {MIN_ITEM_BAHAN} item selesai yang diperingkat.",
                     "Alasan ketidakterpenuhan sebagian tidak dicatat; lihat tabel alasan di halaman Analitik Bahan."],
                    True, label)


def urgensi(items: pd.DataFrame, label: str) -> dict:
    q = "Apakah permintaan urgent lebih sulit terpenuhi daripada permintaan normal?"
    d = items[items["status"].isin(kpi.SELESAI) & items["urgensi"].notna()] if len(items) else items
    if d.empty:
        return _kurang("urgensi", q, "Tidak ada item selesai dengan urgensi tercatat pada filter ini.", label)
    n = d.groupby("urgensi").size()
    gagal = d.assign(tdk=d["status"].isin(["TERBELI_SEBAGIAN", "GAGAL"])).groupby("urgensi")["tdk"].mean() * 100
    bukti = [f"{u}: {int(n[u])} item selesai, {_pct(gagal[u])} tidak terpenuhi penuh." for u in n.index]
    if not {"urgent", "normal"} <= set(n.index) or n.min() < MIN_ITEM_BANDING:
        return _insight("urgensi", q, bukti,
                        f"Perbandingan tidak dibuat: tiap kelompok butuh minimal {MIN_ITEM_BANDING} item selesai.",
                        [], ["Sampel per kelompok terlalu kecil untuk dibandingkan."], False, label)
    selisih = gagal["urgent"] - gagal["normal"]
    if abs(selisih) < AMBANG_SELISIH_PP:
        interp = f"Selisih {abs(selisih):.1f} poin persentase antara urgent dan normal: tidak cukup besar untuk disimpulkan berbeda.".replace(".", ",")
        rek: list[str] = []
    else:
        arah = "lebih sering" if selisih > 0 else "lebih jarang"
        interp = f"Permintaan urgent {arah} tidak terpenuhi penuh daripada normal, selisih {abs(selisih):.1f} poin persentase.".replace(".", ",")
        rek = (["Beri tahu tim belanja untuk memulai item urgent lebih awal."] if selisih > 0 else [])
    return _insight("urgensi", q, bukti, interp, rek,
                    ["Selisih adalah gambaran di data yang tampil, bukan uji sebab-akibat.",
                     "Pada data simulasi, pola urgensi mengikuti aturan simulator."], True, label)


def pasokan(ref: dict, sampai: dt.date | None, kategori: list[str] | None, bahan: list[str] | None,
            label: str) -> dict:
    q = "Bahan mana yang pasokannya rawan?"
    r = keputusan.risiko_supplier(ref, sampai, kategori, bahan)
    if r.empty:
        return _kurang("pasokan", q, "Tidak ada bahan rawan pada filter ini, atau belum ada data penawaran sampai tanggal itu.", label)
    atas = r.head(TOP)
    bukti = [f"{b['nama_bahan']}: {int(b['n_toko_tersedia_minggu_terakhir'])} toko tersedia di minggu terakhir, "
             f"habis/terbatas {int(b['n_obs_tidak_tersedia'])} dari {int(b['n_obs_status_diketahui'])} observasi, "
             f"dipakai {int(b['n_resep'])} resep." for _, b in atas.iterrows()]
    return _insight("pasokan", q, bukti,
                    f"{len(r)} bahan memenuhi aturan rawan (toko tersedia <= 2 atau habis/terbatas >= 25%); "
                    f"{', '.join(atas['nama_bahan'])} teratas menurut jumlah toko lalu pemakaian resep.",
                    ["Siapkan supplier cadangan dan cek ketersediaan lebih awal untuk bahan teratas."],
                    ["Berdasarkan penawaran SINTETIS 8 minggu terakhir; status toko bukan stok saat belanja.",
                     "Harga penawaran bukan pengeluaran aktual."], True, label)


def prakiraan(tabel: pd.DataFrame, pilihan: dict | None, label: str) -> dict:
    q = "Seberapa bisa diandalkan estimasi permintaan minggu depan?"
    if tabel.empty:
        return _kurang("prakiraan", q, "Tabel estimasi kosong.", label)
    ok = int((tabel["status"] == "OK").sum())
    bukti = [f"{ok} dari {len(tabel)} bahan di katalog punya estimasi; {len(tabel) - ok} tanpa riwayat cukup (tidak diisi nol)."]
    batas = ["Target adalah permintaan belanja per minggu, bukan stok habis atau pemakaian.",
             "Data simulasi: akurasi hanya menunjukkan seberapa baik metode meniru simulator."]
    if pilihan:
        rata = pilihan["rata_validasi"]
        terbaik = NAMA_PREDIKTOR.get(pilihan["metode_terpilih_validasi"], pilihan["metode_terpilih_validasi"])
        bukti.append("Median MAE relatif validasi (makin kecil makin baik): " +
                     "; ".join(f"{NAMA_PREDIKTOR.get(k, k)} {v:.3f}".replace(".", ",")
                               for k, v in sorted(rata.items(), key=lambda x: x[1])) + ".")
        interp = (f"Metode dengan validasi terbaik adalah {terbaik}; "
                  + ("ia berupa baseline statistik, jadi tidak ada model machine learning yang dipasang."
                     if not pilihan.get("model_ml_terpasang") else "model ini terpasang."))
    else:
        interp = "Hasil evaluasi metode belum tersedia; estimasi memakai rata-rata 4 minggu."
    return _insight("prakiraan", q, bukti, interp,
                    ["Pakai estimasi sebagai pembanding saat menyusun draf belanja; keputusan akhir tetap di manusia."],
                    batas, True, label)


def semua(items: pd.DataFrame, ref: dict, sampai: dt.date | None, kategori: list[str] | None,
          bahan: list[str] | None, label: str) -> list[dict]:
    return [pengeluaran(items, label), pemenuhan(items, label), urgensi(items, label),
            pasokan(ref, sampai, kategori, bahan, label)]

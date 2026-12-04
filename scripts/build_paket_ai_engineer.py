"""Bangun paket dataset untuk AI Engineer (Oktavian) dari output pipeline DS.

Jalankan setelah `python run_pipeline.py`:
    python scripts/build_paket_ai_engineer.py          # tulis handoff/paket_ai_engineer/ + zip
    python scripts/build_paket_ai_engineer.py --no-zip

Semua data SINTETIS. Script ini hanya menyalin & memformat ulang output DS; tidak mengubah
data/processed, tidak mengubah kode AE, dan tidak mengubah kunci kasus uji asli.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import uuid
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "handoff" / "paket_ai_engineer"
VERSI = "0.1.0"
LABEL = "DATA SINTETIS untuk development/demo, bukan data Sultaf"

# UUID deterministik (UUIDv5) supaya ID kode DS (B001, T01) bisa masuk skema AE yang
# mewajibkan UUID. Ini JEMBATAN SEMENTARA: tipe ID final = keputusan tim (lihat README).
NAMESPACE = uuid.uuid5(uuid.NAMESPACE_DNS, "sultaf-ds.a26-cs130")


def uid(kind: str, kode: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"{kind}:{kode}"))


# Usulan pemetaan 7 label DS -> 4 intent AE (PROPOSED, belum disepakati Oktavian).
PEMETAAN = {
    # label: (usulan_intent_ae, alternatif, in_scope, perlu_review, catatan)
    "buat_draft_belanja": ("procurement_request", "", True, False, "satu-ke-satu"),
    "ubah_porsi": ("procurement_request", "", True, True,
                   "follow-up: hanya bermakna bila ada draft sebelumnya"),
    "tanya_resep": ("procurement_request", "general_faq", True, True,
                    "ambigu: minta draft vs hanya bertanya komposisi"),
    "cari_toko": ("supplier_inquiry", "", True, False, "satu-ke-satu"),
    "cek_harga": ("supplier_inquiry", "", True, False, "banyak-ke-satu: beda harga vs toko hilang"),
    "cek_ketersediaan": ("supplier_inquiry", "urgent_stockout", True, True,
                         "sebagian kalimat bisa dibaca sebagai stok darurat"),
    "di_luar_topik": ("", "general_faq", False, True,
                      "in_scope=false, intent=null; beberapa kalimat bisa general_faq usaha"),
}


def tulis_csv(df: pd.DataFrame, rel: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    df.assign(label_data=LABEL).to_csv(p, index=False, lineterminator="\n")


def tulis_json(obj, rel: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def bangun() -> dict:
    proc = ROOT / "data" / "processed"
    katalog = pd.read_csv(proc / "katalog_bahan.csv")
    resep = pd.read_csv(proc / "resep_standar.csv")
    komposisi = pd.read_csv(proc / "komposisi_resep.csv")
    toko = pd.read_csv(proc / "toko.csv")
    penawaran = pd.read_csv(proc / "penawaran_terkini.csv")
    intent = pd.read_csv(proc / "intent_berlabel.csv")
    kasus = pd.read_csv(proc / "kasus_uji_draft.csv")
    usulan = pd.read_csv(ROOT / "data" / "evaluation" / "kasus_uji_usulan_revisi.csv")
    rekon = pd.read_csv(ROOT / "reports" / "rekonsiliasi_kasus_uji.csv")

    if OUT.exists():
        shutil.rmtree(OUT)

    # 01 katalog & resep (format DS, kolom internal pipeline dibuang)
    tulis_csv(katalog[["id_bahan", "nama_bahan", "alias_nama", "spesifikasi", "satuan_baku",
                       "dimensi_satuan", "kategori"]], "01_katalog_resep/katalog_bahan.csv")
    tulis_csv(resep[["recipe_id", "nama_menu", "porsi_dasar", "satuan_porsi"]],
              "01_katalog_resep/resep_standar.csv")
    tulis_csv(komposisi[["recipe_id", "id_bahan", "jumlah_untuk_porsi_dasar", "satuan",
                         "jumlah_sumber", "satuan_sumber", "flag_cleaning"]],
              "01_katalog_resep/komposisi_resep.csv")

    # 02 toko & harga
    tulis_csv(toko[["id_toko", "nama_toko", "tipe_toko", "alamat", "kecamatan", "kab_kota", "link_maps"]],
              "02_toko_harga/toko.csv")
    tulis_csv(penawaran[["id_toko", "id_bahan", "nama_toko", "nama_bahan", "tanggal_observasi_terakhir",
                         "ketersediaan_observasi_terakhir", "status_harga", "is_fallback_historis",
                         "tanggal_harga", "umur_harga_hari", "harga_per_satuan", "satuan_harga",
                         "harga_per_satuan_baku", "satuan_baku", "catatan_harga"]],
              "02_toko_harga/penawaran_terkini.csv")

    # 03 intent: label asli + usulan pemetaan AE (kolom tambahan, label asli tidak diubah)
    m = intent[["text", "label", "source", "is_synthetic"]].copy()
    m["usulan_intent_ae"] = m.label.map(lambda x: PEMETAAN[x][0])
    m["alternatif_intent_ae"] = m.label.map(lambda x: PEMETAAN[x][1])
    m["usulan_in_scope"] = m.label.map(lambda x: PEMETAAN[x][2])
    m["perlu_review"] = m.label.map(lambda x: PEMETAAN[x][3])
    m["catatan_pemetaan"] = m.label.map(lambda x: PEMETAAN[x][4])
    m["status_pemetaan"] = "PROPOSED"
    tulis_csv(m, "03_intent/intent_berlabel.csv")
    pem = pd.DataFrame([dict(label_ds=k, n_kalimat=int((intent.label == k).sum()), usulan_intent_ae=v[0],
                             alternatif_intent_ae=v[1], usulan_in_scope=v[2], perlu_review=v[3], catatan=v[4],
                             status="PROPOSED") for k, v in PEMETAAN.items()])
    tulis_csv(pem, "03_intent/pemetaan_intent_ds_ke_ae.csv")

    # 04 evaluasi: kasus uji asli TIDAK diubah; usulan & rekonsiliasi terpisah
    tulis_csv(kasus, "04_evaluasi/kasus_uji_draft_ASLI.csv")
    tulis_csv(usulan, "04_evaluasi/kasus_uji_usulan_revisi.csv")
    tulis_csv(rekon, "04_evaluasi/rekonsiliasi_kasus_uji.csv")

    # 05 format API AE (POST /generate: catalog, recipes, supplier_offers)
    catalog = [dict(id_bahan=uid("bahan", r.id_bahan), nama_bahan=r.nama_bahan, satuan=r.satuan_baku,
                    spesifikasi=("" if pd.isna(r.spesifikasi) else str(r.spesifikasi))[:500])
               for r in katalog.itertuples()]
    dilewati = []
    recipes = []
    for r in resep.itertuples():
        ing = []
        for k in komposisi[komposisi.recipe_id == r.recipe_id].itertuples():
            if pd.isna(k.jumlah_untuk_porsi_dasar) or k.jumlah_untuk_porsi_dasar <= 0:
                dilewati.append(dict(jenis="komposisi", recipe_id=r.recipe_id, id_bahan=k.id_bahan,
                                     alasan=f"jumlah kosong (sumber: {k.jumlah_sumber} {k.satuan_sumber}); lihat TC009"))
                continue
            ing.append(dict(id_bahan=uid("bahan", k.id_bahan), quantity=float(k.jumlah_untuk_porsi_dasar), unit=k.satuan))
        recipes.append(dict(recipe_id=r.recipe_id, menu_name=r.nama_menu, base_portions=int(r.porsi_dasar),
                            ingredients=ing))
    offers = []
    for p in penawaran.itertuples():
        if pd.isna(p.harga_per_satuan_baku):
            dilewati.append(dict(jenis="penawaran", id_toko=p.id_toko, id_bahan=p.id_bahan,
                                 alasan="harga tidak diketahui (tidak dikirim sebagai 0)"))
            continue
        if bool(p.is_fallback_historis):
            dilewati.append(dict(jenis="penawaran", id_toko=p.id_toko, id_bahan=p.id_bahan,
                                 alasan=f"{p.status_harga}: harga lama, bukan harga terkini"))
            continue
        offers.append(dict(id_toko=uid("toko", p.id_toko), id_bahan=uid("bahan", p.id_bahan), nama_toko=p.nama_toko,
                           unit=p.satuan_baku, price_per_unit_idr=float(p.harga_per_satuan_baku),
                           available=p.ketersediaan_observasi_terakhir == "tersedia"))
    konteks = dict(catalog=catalog, recipes=recipes, supplier_offers=offers)
    tulis_json(konteks, "05_format_api_ae/generate_context.json")
    tc001 = kasus[kasus.case_id == "TC001"].pesan_koki.iloc[0]
    tulis_json(dict(message=tc001, **konteks), "05_format_api_ae/contoh_request_TC001.json")

    idmap = pd.concat([
        pd.DataFrame(dict(entitas="bahan", kode_ds=katalog.id_bahan, nama=katalog.nama_bahan,
                          uuid_ae=[uid("bahan", x) for x in katalog.id_bahan])),
        pd.DataFrame(dict(entitas="toko", kode_ds=toko.id_toko, nama=toko.nama_toko,
                          uuid_ae=[uid("toko", x) for x in toko.id_toko])),
    ])
    idmap["status"] = "SEMENTARA (tipe ID final = keputusan tim)"
    tulis_csv(idmap, "05_format_api_ae/id_mapping_kode_ke_uuid.csv")
    tulis_csv(pd.DataFrame(dilewati), "05_format_api_ae/baris_tidak_dikirim.csv")

    ringkas = dict(
        katalog=len(catalog), resep=len(recipes), komposisi_terkirim=sum(len(r["ingredients"]) for r in recipes),
        penawaran_total=len(penawaran), penawaran_terkirim=len(offers),
        penawaran_tersedia=sum(o["available"] for o in offers),
        intent=len(intent), intent_per_label=intent.label.value_counts().to_dict(),
        kasus_uji_baris=len(kasus), kasus_uji_case=int(kasus.case_id.nunique()),
        hasil_rekonsiliasi=rekon.hasil.value_counts().to_dict(),
        dilewati=pd.DataFrame(dilewati).groupby("jenis").size().to_dict(),
    )
    return ringkas


def manifest(ringkas: dict) -> None:
    files = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "MANIFEST.json":
            rel = p.relative_to(OUT).as_posix()
            n = sum(1 for _ in p.open(encoding="utf-8")) - 1 if p.suffix == ".csv" else None
            files.append(dict(file=rel, bytes=p.stat().st_size, baris_data=n,
                              sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    tulis_json(dict(paket="paket_ai_engineer", versi=VERSI, label_data=LABEL,
                    sumber="data_science/ run_pipeline.py (branch ds/kemal-data-audit)",
                    ringkasan=ringkas, files=files), "MANIFEST.json")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-zip", action="store_true")
    a = ap.parse_args()
    readme = (ROOT / "handoff" / "PAKET_AI_ENGINEER_README.md").read_text(encoding="utf-8")
    ringkas = bangun()
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    manifest(ringkas)
    print(json.dumps(ringkas, ensure_ascii=False, indent=2))
    if not a.no_zip:
        z = ROOT / "handoff" / f"paket_ai_engineer_v{VERSI}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
            for p in sorted(OUT.rglob("*")):
                if p.is_file():
                    f.write(p, Path("paket_ai_engineer") / p.relative_to(OUT))
        print(f"zip: {z} ({z.stat().st_size/1024:.0f} KiB)")


if __name__ == "__main__":
    main()

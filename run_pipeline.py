"""Jalankan seluruh pipeline DS Sultaf dari workbook mentah.

    .venv\\Scripts\\python run_pipeline.py

Langkah: cleaning -> pembanding v1 -> simulasi histori belanja -> output
integrasi -> dataset FR-09 -> kamus data -> laporan QA. Semua path relatif
ke folder ``data_science``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from sultaf_ds import cleaning, compare_reference, dictionary, kpi, outputs, simulate  # noqa: E402

RAW = ROOT / "data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx"
REF = ROOT / "data/reference/dataset_sintetis_sultaf_jogja_v1.xlsx"


def verify_kasus_uji(kasus: pd.DataFrame, komposisi: pd.DataFrame, resep: pd.DataFrame) -> pd.DataFrame:
    """Cek kasus uji OK berbasis resep: expected_jumlah == komposisi_bersih x n / porsi_dasar."""
    comp = komposisi.set_index(["recipe_id", "id_bahan"])["jumlah_untuk_porsi_dasar"]
    porsi = resep.set_index("recipe_id")["porsi_dasar"]
    rows = []
    for r in kasus[(kasus["expected_status"] == "OK") & kasus["expected_recipe_id"].notna()].itertuples():
        m = re.search(r"(\d+)\s*(porsi|pax|orang|org)", str(r.pesan_koki).lower())
        n = int(m.group(1)) if m else None
        base = comp.get((r.expected_recipe_id, r.expected_id_bahan))
        hitung = base * n / porsi[r.expected_recipe_id] if (n and base is not None and pd.notna(base)) else None
        rows.append(dict(case_id=r.case_id, recipe_id=r.expected_recipe_id, id_bahan=r.expected_id_bahan, n_porsi=n,
                         expected_jumlah=float(r.expected_jumlah), hasil_dari_data_bersih=hitung,
                         cocok=(hitung is not None and abs(hitung - float(r.expected_jumlah)) < 1e-6)))
    return pd.DataFrame(rows)


def relation_checks(t: dict[str, pd.DataFrame], sim: pd.DataFrame) -> pd.DataFrame:
    checks = [
        ("komposisi_resep.recipe_id -> resep_standar", t["komposisi_resep"]["recipe_id"], set(t["resep_standar"]["recipe_id"])),
        ("komposisi_resep.id_bahan -> katalog_bahan", t["komposisi_resep"]["id_bahan"], set(t["katalog_bahan"]["id_bahan"])),
        ("riwayat_penawaran.id_bahan -> katalog_bahan", t["riwayat_penawaran"]["id_bahan"], set(t["katalog_bahan"]["id_bahan"])),
        ("riwayat_penawaran.id_toko -> toko", t["riwayat_penawaran"]["id_toko"], set(t["toko"]["id_toko"])),
        ("kasus_uji.expected_id_bahan -> katalog_bahan", t["kasus_uji_draft"]["expected_id_bahan"].dropna(), set(t["katalog_bahan"]["id_bahan"])),
        ("kasus_uji.expected_recipe_id -> resep_standar", t["kasus_uji_draft"]["expected_recipe_id"].dropna(), set(t["resep_standar"]["recipe_id"])),
        ("histori_simulasi.id_bahan -> katalog_bahan", sim["id_bahan"], set(t["katalog_bahan"]["id_bahan"])),
        ("histori_simulasi.id_toko_aktual -> toko", sim["id_toko_aktual"].dropna(), set(t["toko"]["id_toko"])),
    ]
    rows = [dict(relasi=name, baris_dicek=int(len(s)), baris_putus=int((~s.isin(ref)).sum())) for name, s, ref in checks]
    keys = [("katalog_bahan", ["id_bahan"]), ("resep_standar", ["recipe_id"]), ("komposisi_resep", ["recipe_id", "id_bahan"]),
            ("toko", ["id_toko"]), ("riwayat_penawaran", ["id_toko", "id_bahan", "tanggal_harga"]),
            ("penawaran_terkini", ["id_toko", "id_bahan"]), ("intent_berlabel", ["text"])]
    for name, k in keys:
        rows.append(dict(relasi=f"kunci unik {name} {tuple(k)}", baris_dicek=int(len(t[name])), baris_putus=int(t[name].duplicated(k).sum())))
    rows.append(dict(relasi="kunci unik histori_simulasi request_item_id", baris_dicek=int(len(sim)),
                     baris_putus=int(sim["request_item_id"].duplicated().sum())))
    return pd.DataFrame(rows)


def md_table(df: pd.DataFrame, max_rows: int = 60) -> str:
    df = df.head(max_rows).astype(object).where(pd.notna(df.head(max_rows)), "")
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(str(v).replace("|", r"\|").replace("\n", " ") for v in row) + " |" for row in df.values]
    return "\n".join([head, sep, *body])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, default=RAW)
    ap.add_argument("--reference", type=Path, default=REF)
    args = ap.parse_args()
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")

    print(f"[1/7] cleaning {args.raw.name}")
    res = cleaning.run(args.raw, ROOT / "config")
    t = res.tables
    proc = ROOT / "data/processed"
    proc.mkdir(parents=True, exist_ok=True)
    for name, df in t.items():
        df.to_csv(proc / f"{name}.csv", index=False)
    (ROOT / "data/review").mkdir(parents=True, exist_ok=True)
    res.review.to_csv(ROOT / "data/review/review_queue.csv", index=False)
    res.log.to_csv(ROOT / "reports/cleaning_log.csv", index=False)

    print("[2/7] pembanding v1")
    comp_summary = None
    if args.reference.exists():
        comp_summary, details = compare_reference.compare(t, args.reference)
        comp_summary.to_csv(ROOT / "reports/perbandingan_v1.csv", index=False)
        with pd.ExcelWriter(ROOT / "reports/perbandingan_v1_detail.xlsx") as xw:
            comp_summary.to_excel(xw, sheet_name="ringkasan", index=False)
            for k, v in details.items():
                v.to_excel(xw, sheet_name=k[:31], index=False)

    print("[3/7] simulasi histori belanja")
    sim = simulate.simulate(t["katalog_bahan"], t["resep_standar"], t["komposisi_resep"], t["riwayat_penawaran"])
    (ROOT / "data/simulation").mkdir(parents=True, exist_ok=True)
    sim.to_csv(ROOT / "data/simulation/histori_belanja_simulasi.csv", index=False)
    (ROOT / "data/simulation/asumsi_simulasi.json").write_text(
        json.dumps({"seed": simulate.SEED, "sumber_data": simulate.SOURCE, "asumsi": simulate.ASUMSI}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    print("[4/7] output integrasi")
    integ = ROOT / "outputs/integration"
    info = outputs.build_integration_outputs(sim, t["riwayat_penawaran"], t["komposisi_resep"], t["katalog_bahan"], t["toko"], integ, now)
    manual = pd.read_csv(ROOT / "tests/fixtures/transaksi_uji_manual.csv")
    outputs.write_json(integ / "contoh_kpi_uji_manual.json", outputs.envelope(
        "contoh_kpi_uji_manual", manual, kpi.ringkasan_pengeluaran(manual),
        {k: kpi.DEFINISI[k] for k in ["total_pengeluaran_tercatat_idr", "cakupan_harga_pct", "pct_terpenuhi_penuh", "pct_gagal"]}, now))

    print("[5/7] dataset FR-09")
    fr09 = outputs.build_fr09_dataset(sim, t["riwayat_penawaran"], ROOT / "outputs/fr09/fr09_kuantitas_mingguan.csv")
    base = outputs.baseline_fr09(fr09)
    base.to_csv(ROOT / "outputs/fr09/baseline_test.csv", index=False)

    print("[6/7] kamus data")
    dd = dictionary.build({**t, "histori_belanja_simulasi": sim})
    dd.to_csv(ROOT / "reports/data_dictionary.csv", index=False)
    with open(ROOT / "reports/data_dictionary.md", "w", encoding="utf-8") as f:
        f.write("# Kamus Data DS Sultaf\n\nDibuat otomatis oleh `run_pipeline.py` pada " + now +
                ". Arti kolom ditulis manual di `src/sultaf_ds/dictionary.py`; tipe, contoh, dan % kosong diambil dari data hasil run ini.\n\n"
                "**Semua tabel berisi data SINTETIS/SIMULASI.** Kolom `is_dummy` / `is_simulasi` wajib ikut ditampilkan bila data dipakai di web.\n")
        for table, g in dd.groupby("tabel", sort=False):
            f.write(f"\n## {table}\n\nGrain: {g['grain'].iloc[0]}\n\n")
            f.write(md_table(g.drop(columns=["tabel", "grain"]), 100) + "\n")

    print("[7/7] laporan QA")
    kasus_check = verify_kasus_uji(t["kasus_uji_draft"], t["komposisi_resep"], t["resep_standar"])
    kasus_check.to_csv(ROOT / "reports/verifikasi_kasus_uji.csv", index=False)
    rel = relation_checks(t, sim)
    rel.to_csv(ROOT / "reports/cek_relasi_kunci.csv", index=False)
    review_counts = res.review.groupby(["sheet", "kode_isu"]).size().rename("jumlah").reset_index()
    status_counts = sim["status"].value_counts().rename_axis("status").rename("jumlah").reset_index()
    summary = {
        "dibuat_pada": now, **res.qa,
        "review_per_isu": review_counts.to_dict("records"),
        "relasi_dan_kunci": rel.to_dict("records"),
        "verifikasi_kasus_uji": {"dicek": int(len(kasus_check)), "cocok": int(kasus_check["cocok"].sum())},
        "simulasi": {"baris": int(len(sim)), "permintaan": int(sim["request_id"].nunique()), "status": status_counts.to_dict("records")},
        "output_integrasi": info,
        "baseline_fr09": base.to_dict("records"),
    }
    (ROOT / "reports/qa_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    write_qa_md(res, comp_summary, review_counts, rel, kasus_check, sim, status_counts, info, now)
    print("Selesai. Lihat reports/qa_report.md")


def write_qa_md(res, comp_summary, review_counts, rel, kasus_check, sim, status_counts, info, now):
    inp = res.qa["input"]["baris_mentah_per_sheet"]
    out = res.qa["output_baris"]
    pairs = [("Katalog Bahan", "katalog_bahan"), ("Resep Standar", "resep_standar"), ("Komposisi Resep", "komposisi_resep"),
             ("Supplier dan Penawaran", "riwayat_penawaran"), ("Supplier dan Penawaran", "toko"),
             ("Supplier dan Penawaran", "penawaran_terkini"), ("Kalimat Intent Berlabel", "intent_berlabel"),
             ("Kasus Uji Draft Belanja", "kasus_uji_draft")]
    dup = res.log[res.log["kode_perubahan"] == "duplikat_dihapus"].set_index("sheet")["jumlah_baris"]
    rv = res.review.groupby("sheet").size()
    io = pd.DataFrame([dict(sheet_mentah=s, baris_masuk=inp[s], tabel_bersih=o, baris_keluar=out[o],
                            duplikat_digabung=int(dup.get(s, 0)) if o not in ("toko", "penawaran_terkini") else "",
                            entri_review=int(rv.get(s, 0)) if o not in ("toko", "penawaran_terkini") else "")
                       for s, o in pairs])
    lines = [
        "# Laporan QA Cleaning Data Sultaf", "",
        f"Dibuat otomatis: {now}. Input: `{res.qa['input']['file']}` (sha256 `{res.qa['input']['sha256'][:16]}...`).",
        "Workbook mentah hanya dibaca, tidak diubah. **Seluruh data sintetis; histori belanja = simulasi.**", "",
        "## 1. Jumlah masuk dan keluar", "", md_table(io), "",
        "Catatan: `toko` diturunkan dari sheet penawaran (16 ID toko unik). `penawaran_terkini` = baris valid terbaru per pasangan toko-bahan.",
        "Duplikat pada penawaran dihitung dengan kunci (id_toko, id_bahan, tanggal_harga): riwayat tanggal berbeda TIDAK dihapus.", "",
        "## 2. Perubahan otomatis (cleaning log)", "", md_table(res.log), "",
        "## 3. Baris yang perlu review", "",
        f"Total entri review: **{len(res.review)}**. File lengkap: `data/review/review_queue.csv`.", "", md_table(review_counts), "",
        "## 4. Kunci dan relasi", "", md_table(rel), "",
        "## 5. Verifikasi kasus uji Gen AI terhadap komposisi bersih", "",
        f"Kasus OK berbasis resep yang dicek: {len(kasus_check)}; cocok: {int(kasus_check['cocok'].sum())}. "
        "Rumus: komposisi_bersih x porsi_pesan / porsi_dasar. Yang tidak cocok:", "",
        md_table(kasus_check[~kasus_check["cocok"]]) if (~kasus_check["cocok"]).any() else "(tidak ada)", "",
    ]
    if comp_summary is not None:
        lines += ["## 6. Pembanding dengan v1 (referensi hasil cleaning)", "",
                  "v1 hanya pembanding. Pipeline tidak memakai nilai v1 kecuali enrichment kategori & atribut toko.", "",
                  md_table(comp_summary), "", "Detail per baris: `reports/perbandingan_v1_detail.xlsx`.", ""]
    lines += ["## 7. Histori belanja simulasi", "",
              f"{len(sim)} item dari {sim['request_id'].nunique()} permintaan. Seed {simulate.SEED}.", "", md_table(status_counts), "",
              "## 8. Ringkasan output integrasi", "", "```json", json.dumps(info, ensure_ascii=False, indent=2, default=str), "```", ""]
    (ROOT / "reports/qa_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

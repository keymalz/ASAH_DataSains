"""Jalankan seluruh pipeline DS Sultaf dari workbook mentah.

    .venv\\Scripts\\python run_pipeline.py                 # normal
    .venv\\Scripts\\python run_pipeline.py --tanpa-enrichment  # bukti cleaning tidak butuh data v1

Input WAJIB : data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx (hanya dibaca)
              config/enrichment_katalog.csv, config/enrichment_toko.csv, config/konversi_khusus.csv
Input OPSIONAL: data/reference/dataset_sintetis_sultaf_jogja_v1.xlsx (hanya untuk pembanding;
              bila tidak ada, langkah pembanding DILEWATI dan dicatat di laporan QA)

Langkah: cleaning + rekonsiliasi -> pembanding v1 -> simulasi -> output integrasi -> FR-09 + audit
kebocoran -> validasi independen (outlier, kasus uji) -> kamus data -> laporan QA.
Semua path relatif ke akar repo ``sultaf-data-science``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from sultaf_ds import (cleaning, compare_reference, dictionary, item_import, kasus_uji, kpi,  # noqa: E402
                       outputs, simulate, validation)

RAW = ROOT / "data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx"
REF = ROOT / "data/reference/dataset_sintetis_sultaf_jogja_v1.xlsx"


class PipelineError(RuntimeError):
    pass


def contoh_ledger_item(t: dict) -> pd.DataFrame:
    """Ledger contoh untuk kamus data, dibangun dari fixture uji (bukan dari data/client_batches)."""
    with tempfile.TemporaryDirectory() as tmp:
        ledger = Path(tmp) / "ledger.csv"
        for nama in ["01_batch_awal.csv", "02_batch_update.csv"]:
            # akhiran baris diseragamkan agar sha256 contoh sama di checkout Windows maupun Linux
            isi = b"\n".join((ROOT / "contracts/contoh/skenario_e2e" / nama).read_bytes().splitlines()) + b"\n"
            item_import.impor(isi, nama, ledger, t["katalog_bahan"], t["toko"], "skenario_e2e (uji)", True,
                              now="2026-12-08T00:00:00")
        return pd.read_csv(ledger)


def relation_checks(t: dict[str, pd.DataFrame], sim: pd.DataFrame) -> pd.DataFrame:
    checks = [
        ("komposisi_resep.recipe_id -> resep_standar", t["komposisi_resep"]["recipe_id"], set(t["resep_standar"]["recipe_id"])),
        ("komposisi_resep.id_bahan -> katalog_bahan", t["komposisi_resep"]["id_bahan"], set(t["katalog_bahan"]["id_bahan"])),
        ("riwayat_penawaran.id_bahan -> katalog_bahan", t["riwayat_penawaran"]["id_bahan"], set(t["katalog_bahan"]["id_bahan"])),
        ("riwayat_penawaran.id_toko -> toko", t["riwayat_penawaran"]["id_toko"], set(t["toko"]["id_toko"])),
        ("penawaran_terkini.(id_toko,id_bahan) -> riwayat", pd.Series(list(zip(t["penawaran_terkini"].id_toko, t["penawaran_terkini"].id_bahan))),
         set(zip(t["riwayat_penawaran"].id_toko, t["riwayat_penawaran"].id_bahan))),
        ("kasus_uji.expected_id_bahan -> katalog_bahan", t["kasus_uji_draft"]["expected_id_bahan"].dropna(), set(t["katalog_bahan"]["id_bahan"])),
        ("kasus_uji.expected_recipe_id -> resep_standar", t["kasus_uji_draft"]["expected_recipe_id"].dropna(), set(t["resep_standar"]["recipe_id"])),
        ("histori_simulasi.id_bahan -> katalog_bahan", sim["id_bahan"], set(t["katalog_bahan"]["id_bahan"])),
        ("histori_simulasi.id_toko_aktual -> toko", sim["id_toko_aktual"].dropna(), set(t["toko"]["id_toko"])),
    ]
    rows = [dict(relasi=name, baris_dicek=int(len(s)), baris_putus=int((~s.isin(ref)).sum())) for name, s, ref in checks]
    keys = [("katalog_bahan", ["id_bahan"]), ("resep_standar", ["recipe_id"]), ("komposisi_resep", ["recipe_id", "id_bahan"]),
            ("toko", ["id_toko"]), ("riwayat_penawaran", ["id_toko", "id_bahan", "tanggal_harga"]),
            ("penawaran_terkini", ["id_toko", "id_bahan"]), ("intent_berlabel", ["text"]),
            ("kasus_uji_draft", ["sumber_baris_excel"])]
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
    ap.add_argument("--tanpa-enrichment", action="store_true",
                    help="jalankan cleaning tanpa config/enrichment_* (kategori & atribut toko kosong); "
                         "output ditulis ke folder sementara, bukan data/processed")
    args = ap.parse_args()
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")

    print(f"[1/8] cleaning {args.raw.name}")
    res = cleaning.run(args.raw, ROOT / "config", use_enrichment=not args.tanpa_enrichment)
    if not res.rekonsiliasi["cocok"].all():
        raise PipelineError("Rekonsiliasi baris gagal:\n" + res.rekonsiliasi.to_string())
    if args.tanpa_enrichment:
        print("  mode --tanpa-enrichment: cleaning selesai tanpa enrichment; jumlah baris:", res.qa["output_baris"])
        print("  rekonsiliasi cocok:", bool(res.rekonsiliasi["cocok"].all()), "(output tidak ditulis)")
        return
    t = res.tables
    proc = ROOT / "data/processed"
    proc.mkdir(parents=True, exist_ok=True)
    for name, df in t.items():
        df.to_csv(proc / f"{name}.csv", index=False)
    (ROOT / "data/review").mkdir(parents=True, exist_ok=True)
    res.review.to_csv(ROOT / "data/review/review_queue.csv", index=False)
    res.lineage.to_csv(ROOT / "data/review/lineage_baris_mentah.csv", index=False)
    res.log.to_csv(ROOT / "reports/cleaning_log.csv", index=False)
    res.rekonsiliasi.to_csv(ROOT / "reports/rekonsiliasi_baris.csv", index=False)

    print("[2/8] pembanding v1")
    comp_summary = None
    if args.reference.exists():
        comp_summary, details = compare_reference.compare(t, args.reference)
        comp_summary.to_csv(ROOT / "reports/perbandingan_v1.csv", index=False)
        with pd.ExcelWriter(ROOT / "reports/perbandingan_v1_detail.xlsx") as xw:
            comp_summary.to_excel(xw, sheet_name="ringkasan", index=False)
            for k, v in details.items():
                v.to_excel(xw, sheet_name=k[:31], index=False)
        pembanding = {"status": "dijalankan", "file": args.reference.name, "sha256": cleaning.file_sha256(args.reference)}
    else:
        print(f"  DILEWATI: {args.reference} tidak ada (opsional; output cleaning tidak bergantung padanya)")
        pembanding = {"status": "dilewati_file_tidak_ada", "file": str(args.reference)}

    print("[3/8] simulasi histori belanja")
    sim = simulate.simulate(t["katalog_bahan"], t["resep_standar"], t["komposisi_resep"], t["riwayat_penawaran"])
    kpi.validasi_item(sim)
    (ROOT / "data/simulation").mkdir(parents=True, exist_ok=True)
    sim.to_csv(ROOT / "data/simulation/histori_belanja_simulasi.csv", index=False)
    (ROOT / "data/simulation/asumsi_simulasi.json").write_text(
        json.dumps({"seed": simulate.SEED, "sumber_data": simulate.SOURCE, "asumsi": simulate.ASUMSI}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    print("[4/8] output integrasi")
    integ = ROOT / "outputs/integration"
    info = outputs.build_integration_outputs(sim, t["riwayat_penawaran"], t["komposisi_resep"], t["katalog_bahan"], t["toko"], integ, now)
    info["penawaran_terkini"] = outputs.build_penawaran_output(t["penawaran_terkini"], integ, now)
    manual = pd.read_csv(ROOT / "tests/fixtures/transaksi_uji_manual.csv")
    outputs.write_json(integ / "contoh_kpi_uji_manual.json", outputs.envelope(
        "contoh_kpi_uji_manual", manual, kpi.ringkasan_pengeluaran(manual),
        {k: kpi.DEFINISI[k] for k in ["total_pengeluaran_tercatat_idr", "cakupan_harga_pct", "pct_terpenuhi_penuh",
                                      "pct_terbeli_sebagian", "pct_gagal"]}, now, jenis_data="UJI_MANUAL"))

    print("[5/8] dataset FR-09 + audit kebocoran")
    fr09 = outputs.build_fr09_dataset(sim, t["riwayat_penawaran"], ROOT / "outputs/fr09/fr09_kuantitas_mingguan.csv")
    base = outputs.baseline_fr09(fr09)
    base.assign(label_data=outputs.LABEL_SIMULASI).to_csv(ROOT / "outputs/fr09/baseline_test.csv", index=False)
    (ROOT / "outputs/fr09/fr09_spesifikasi.json").write_text(
        json.dumps(outputs.fr09_spesifikasi(fr09, now), ensure_ascii=False, indent=2), encoding="utf-8")
    leak_rows, leak = outputs.audit_kebocoran_fr09(fr09, sim, t["riwayat_penawaran"])
    leak_rows.to_csv(ROOT / "reports/audit_kebocoran_fr09.csv", index=False)
    if not leak["semua_fitur_bebas_data_masa_depan"] or not leak["train_sebelum_test"]:
        raise PipelineError(f"Audit kebocoran FR-09 gagal: {leak}")

    print("[6/8] validasi independen (outlier, kasus uji)")
    val = validation.evaluasi_independen(t["riwayat_penawaran"])
    val.to_csv(ROOT / "reports/validasi_independen_outlier.csv", index=False)
    sens = validation.sensitivitas_ambang()
    sens.to_csv(ROOT / "reports/sensitivitas_ambang_outlier.csv", index=False)
    rek = kasus_uji.rekonsiliasi(t["kasus_uji_draft"], t["katalog_bahan"], t["resep_standar"], t["komposisi_resep"],
                                 t["riwayat_penawaran"])
    rek.to_csv(ROOT / "reports/rekonsiliasi_kasus_uji.csv", index=False)
    rek_sum = kasus_uji.ringkasan(rek)

    print("[7/8] kamus data")
    dd = dictionary.build({**t, "histori_belanja_simulasi": sim, "ledger_item_belanja": contoh_ledger_item(t)})
    dd.to_csv(ROOT / "reports/data_dictionary.csv", index=False)
    with open(ROOT / "reports/data_dictionary.md", "w", encoding="utf-8") as f:
        f.write("# Kamus Data DS Sultaf\n\nDibuat otomatis oleh `run_pipeline.py` pada " + now +
                ". Arti kolom ditulis manual di `src/sultaf_ds/dictionary.py`; tipe, contoh, dan % kosong diambil dari data hasil run ini.\n\n"
                "**Semua tabel dan contoh berisi data SINTETIS/SIMULASI/UJI.** Kolom `is_dummy` / `is_simulasi` wajib ikut ditampilkan bila data dipakai di web. "
                "`ledger_item_belanja` di komputer pengguna bisa berisi data lapangan (`is_simulasi = False`); ledger itu tidak masuk git.\n")
        for table, g in dd.groupby("tabel", sort=False):
            f.write(f"\n## {table}\n\nGrain: {g['grain'].iloc[0]}\n\n")
            f.write(md_table(g.drop(columns=["tabel", "grain"]), 100) + "\n")

    print("[8/8] laporan QA")
    rel = relation_checks(t, sim)
    rel.to_csv(ROOT / "reports/cek_relasi_kunci.csv", index=False)
    if rel["baris_putus"].sum():
        raise PipelineError("Relasi/kunci putus:\n" + rel[rel.baris_putus > 0].to_string())
    review_counts = res.review.groupby(["sheet", "kode_isu"]).size().rename("jumlah").reset_index()
    status_counts = sim["status"].value_counts().rename_axis("status").rename("jumlah").reset_index()
    summary = {
        "dibuat_pada": now, **res.qa,
        "pembanding_v1": pembanding,
        "rekonsiliasi_baris": res.rekonsiliasi.to_dict("records"),
        "review_per_isu": review_counts.to_dict("records"),
        "relasi_dan_kunci": rel.to_dict("records"),
        "rekonsiliasi_kasus_uji": rek_sum.to_dict("records"),
        "simulasi": {"baris": int(len(sim)), "permintaan": int(sim["request_id"].nunique()), "status": status_counts.to_dict("records")},
        "output_integrasi": info,
        "fr09": {"baris_per_split": fr09["split"].value_counts().to_dict(), "cutoff_test": fr09.attrs.get("cutoff_test"),
                 "audit_kebocoran": leak, "baseline": base.to_dict("records")},
        "validasi_independen_outlier": val.to_dict("records"),
        "sensitivitas_ambang": sens.to_dict("records"),
    }
    (ROOT / "reports/qa_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    write_qa_md(res, comp_summary, pembanding, review_counts, rel, rek, rek_sum, sim, status_counts, info, fr09, leak, val, sens, now)
    print("Selesai. Lihat reports/qa_report.md")


def write_qa_md(res, comp_summary, pembanding, review_counts, rel, rek, rek_sum, sim, status_counts, info, fr09, leak, val, sens, now):
    lines = [
        "# Laporan QA Cleaning Data Sultaf", "",
        f"Dibuat otomatis: {now}. Input: `{res.qa['input']['file']}` (sha256 `{res.qa['input']['sha256'][:16]}...`).",
        "Workbook mentah hanya dibaca, tidak diubah. **Seluruh data sintetis; histori belanja = simulasi.**", "",
        "## 1. Rekonsiliasi baris mentah -> tabel bersih", "",
        "Setiap baris mentah punya status di `data/review/lineage_baris_mentah.csv`. "
        "`selisih` = mentah - (dipertahankan + duplikat + dikeluarkan) dan harus 0.", "",
        md_table(res.rekonsiliasi.drop(columns=["tabel_bersih"])), "",
        "Tabel turunan (bukan 1 baris mentah = 1 baris bersih): `toko` (16 id unik dari sheet penawaran), "
        "`penawaran_terkini` (1 baris per pasangan toko-bahan).",
        f"Status harga `penawaran_terkini`: {res.qa['penawaran_terkini_status_harga']}. "
        "FALLBACK = harga lama, bukan harga terkini terverifikasi.", "",
        "## 2. Perubahan otomatis (cleaning log)", "", md_table(res.log), "",
        "## 3. Baris yang perlu review", "",
        f"Total entri review: **{len(res.review)}**. File lengkap: `data/review/review_queue.csv`.", "", md_table(review_counts), "",
        "## 4. Audit tanggal ambigu", "",
        "```json", json.dumps(res.qa["audit_tanggal"], ensure_ascii=False, indent=2), "```",
        "Tanggal angka dibaca hari-bulan-tahun. Bukti: semua tanggal hasil parsing jatuh hari Senin dan membentuk "
        "kalender 53 minggu; tidak satu pun bacaan alternatif bulan-hari jatuh di kalender itu.", "",
        "## 5. Kunci dan relasi", "", md_table(rel), "",
        "## 6. Rekonsiliasi kasus uji Gen AI (304 baris, tidak ada yang dibuang)", "",
        md_table(rek_sum), "", "Baris yang tidak COCOK/KONSISTEN:", "",
        md_table(rek[~rek["hasil"].isin(["COCOK", "KONSISTEN"])][["case_id", "pesan_koki", "expected_status", "kelompok_evaluasi", "hasil", "alasan"]]), "",
    ]
    if comp_summary is not None:
        lines += ["## 7. Pembanding dengan v1 (validasi terhadap referensi, BUKAN evaluasi independen)", "",
                  "v1 hanya pembanding. Pipeline tidak memakai nilai v1 kecuali enrichment kategori & atribut toko "
                  "(lewat `config/`, lihat `config/PROVENANCE.json`). Angka deteksi outlier di sini in-sample: aturan "
                  "disesuaikan sambil melihat label v1. Evaluasi independen ada di bagian 8.", "",
                  md_table(comp_summary), "", "Detail per baris: `reports/perbandingan_v1_detail.xlsx`.", ""]
    else:
        lines += ["## 7. Pembanding dengan v1", "", f"DILEWATI: {pembanding}", ""]
    lines += ["## 8. Evaluasi independen detektor outlier", "",
              "Ground truth = anomali yang disuntikkan (bukan label v1). `seri_sintetis_baru` memakai seed yang belum "
              "pernah dipakai; anomali x1,5 dan x0,5 sengaja di bawah ambang.", "",
              md_table(val, 80), "", "Sensitivitas ambang (seri sintetis baru, varian dua sisi):", "", md_table(sens), "",
              "## 9. Dataset FR-09: audit kebocoran", "",
              "```json", json.dumps(leak, ensure_ascii=False, indent=2), "```",
              f"Baris per split: {fr09['split'].value_counts().to_dict()}. Detail: `reports/audit_kebocoran_fr09.csv`, "
              "`outputs/fr09/fr09_spesifikasi.json`.", "",
              "## 10. Histori belanja simulasi", "",
              f"{len(sim)} item dari {sim['request_id'].nunique()} permintaan. Seed {simulate.SEED}. Lolos `kpi.validasi_item`.", "",
              md_table(status_counts), "",
              "## 11. Ringkasan output integrasi", "", "```json", json.dumps(info, ensure_ascii=False, indent=2, default=str), "```", ""]
    (ROOT / "reports/qa_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

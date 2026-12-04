# DRAFT deskripsi Pull Request (JANGAN dibuka dulu)

Status: **draf lokal**. PR baru dibuka setelah tim menyepakati branch basis integrasi. `main` masih berisi Initial commit saja.

---

**Judul:** ds: pipeline data, QA, dan paket handoff Data Science (data sintetis)

## Ringkasan
Branch ini berisi folder `data_science/` saja. Tidak ada file tim lain yang diubah. Isinya:
- **Pipeline:** cleaning yang bisa dijalankan ulang dari workbook sintetis, dengan lineage per baris dan rekonsiliasi jumlah.
- **Data:** histori belanja simulasi berseed (berlabel), KPI pengadaan yang divalidasi dengan hitungan tangan, dan dataset FR-09 dengan split temporal dan audit kebocoran.
- **Kolaborasi:** kontrak data analitik **v0.2.0 PROPOSED** dan paket handoff untuk Full-stack, ML, dan Gen AI.

## Cara verifikasi
```powershell
cd data_science
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-lock.txt
.\.venv\Scripts\python run_pipeline.py
.\.venv\Scripts\python -m unittest discover -s tests -v
```

## Yang perlu direview tim
- `data_science/contracts/KONTRAK_DATA_ANALITIK.md`: basis skema, tipe ID, status per item.
- `data_science/handoff/GENAI_OKTAVIAN_HANDOFF.md`: pemetaan intent 7 → 4, TC009, TC027-R1.
- `data_science/handoff/FARIZ_FR09_HANDOFF.md`: pembagian eksperimen FR-09.

## Catatan
- Semua data sintetis/simulasi dan bukan kondisi Sultaf.
- Tidak ada deploy dan tidak ada perubahan database.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

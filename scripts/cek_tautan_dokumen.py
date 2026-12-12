"""Pastikan setiap jalur berkas yang disebut dalam backtick di dokumen utama benar-benar ada."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOKUMEN = ["README.md", "PROJECT_STATE.md", "docs/asah_checklist.md", "docs/srs_compliance.md", "docs/integrasi.md",
           "docs/project_brief_kontribusi_ds.md", "docs/tracker.md"]
POLA = re.compile(r"`([A-Za-z0-9_./\-]+(?:/[A-Za-z0-9_./\-]*|\.(?:py|md|csv|json|yml|yaml|patch|txt|png|ipynb|xlsx)))`")


ABAIKAN = {"keymalz/asah_ds", "integration/ds-analytics-link", "ds/usulan-urgent-stockout", "/_stcore/health", "/api/barang",
           "/api/pesanan", "/api/barang-masuk", "tools/train_intent.py", "docs/intent-labels-oktavian-proposal.csv",
           "Morxidia/asah_kece", "Morxidia/asah_api", "Morxidia/asah_frontend", "oktavianprstyd/Asah_AE", "data_science/",
           "feature/login-ui", "feature/supabase-auth", "ds/kemal-data-audit", "/flow/pesanan", "/flow/barang-masuk",
           "OK/DATA_TIDAK_CUKUP/TIDAK_ADA_RIWAYAT"}


def ada(m: str, dokumen: str) -> bool:
    if any((b / m).exists() for b in (ROOT, ROOT / "docs", (ROOT / dokumen).parent)):
        return True
    nama = m.rstrip("/")
    if "/" not in nama:  # nama berkas atau folder tanpa induk: cari di seluruh repo
        return any(True for x in ROOT.rglob(nama) if ".venv" not in x.parts and ".git" not in x.parts)
    return any(True for x in ROOT.rglob(nama.split("/")[-1]) if x.as_posix().endswith(nama) and ".venv" not in x.parts)


def main() -> int:
    hilang = []
    for d in DOKUMEN:
        teks = (ROOT / d).read_text(encoding="utf-8")
        for m in POLA.findall(teks):
            if m in ABAIKAN or any(c in m for c in ("*", "<", ">")) or m.startswith(("http", ".venv", ".\\")):
                continue
            if not ada(m, d):
                hilang.append((d, m))
    for d, m in sorted(set(hilang)):
        print(f"HILANG  {d}: {m}")
    print(f"{len(set(hilang))} jalur tidak ditemukan")
    return 1 if hilang else 0


if __name__ == "__main__":
    sys.exit(main())

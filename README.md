# ARS-DataScience

Eksplorasi data dan eksperimen model Data Science untuk PT Andalan Rapih Sejahtera.

Bagian Data Science capstone Asah 2026, tim **A26-CS211**, untuk UMKM **PT Andalan Rapih Sejahtera (ARS)**.
Fitur AI yang dikerjakan: **rekomendasi part server berdasarkan kebutuhan yang dijelaskan client** di halaman konsultasi website ARS.

Seluruh berkas proyek berada di dalam folder **[`ARS-ServerRecommendation/`](./ARS-ServerRecommendation)** — dokumentasi lengkap ada di [`ARS-ServerRecommendation/README.md`](./ARS-ServerRecommendation/README.md).

## Struktur Repositori

```text
.
├── README.md                       # Dokumen ini (level repositori)
├── .gitignore                      # Aturan ignore Python + macOS (.DS_Store)
└── ARS-ServerRecommendation/       # Folder proyek (seluruh isi pekerjaan)
    ├── README.md                   # Dokumentasi proyek
    ├── requirements.txt            # Dependensi Python (pandas, numpy, matplotlib, jupyter)
    ├── data/
    │   ├── raw/                    # Data mentah (belum divalidasi)
    │   └── processed/              # Data bersih + dataset training
    ├── docs/                       # Data dictionary & asumsi sizing
    ├── notebooks/                  # Notebook EDA, pembersihan, validasi
    └── scripts/                    # Skrip dataset, katalog, kompatibilitas, rekomendasi
```

## Menjalankan Proyek

```bash
cd ARS-ServerRecommendation
pip install -r requirements.txt

# bangun ulang dataset (deterministik, seed tetap)
python scripts/generate_dataset.py

# jalankan notebook EDA
jupyter notebook notebooks/01_eda_pembersihan_validasi.ipynb
```

## Alur Data

1. `scripts/generate_dataset.py` → menghasilkan dataset sintetis di `data/raw/` dan `data/processed/` (memakai `catalog.py`, `compatibility.py`, `recommender.py`).
2. `scripts/catalog.py` → katalog part server ARS (harga & spesifikasi) sebagai sumber kebenaran `data/processed/parts_catalog.csv`.
3. `scripts/recommender.py` → recommender rule-based (baseline pakar) yang melabeli rekomendasi: sizing dari kebutuhan client → kombinasi part termurah yang lolos aturan.
4. `scripts/compatibility.py` → pemeriksa kompatibilitas konfigurasi (dipakai sebagai *guard* tim AI sebelum rekomendasi ditampilkan ke client).
5. `scripts/text_baseline.py` → baseline ekstraksi kebutuhan dari teks (keyword + regex), patokan minimal yang harus dikalahkan model AI.

## Anggota Tim

| Nama | Peran |
| ---- | ----- |
| Arby Ali | Data Science |

> Catatan: repo ini bersifat privat. Hubungi ketua tim untuk akses kontribusi.

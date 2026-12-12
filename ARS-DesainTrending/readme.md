# ARS-DesainTrending: MakerWorld Trending Scraper & Recommender

Scraper desain 3D yang sedang trending di [MakerWorld](https://makerworld.com), lengkap dengan pembersihan data,
**Trending Score**, estimasi biaya cetak, dan model rekomendasi hybrid (TF-IDF + tren).
Dibuat untuk proyek capstone; data hasil scraping dikirim ke server API Tim AI.

## Fitur

- Scraping halaman _hot score_ MakerWorld memakai Playwright (mencegat respons JSON, dengan cadangan baca kartu HTML)
- Pembersihan data: hapus duplikat, validasi judul dan URL gambar, konversi metrik ke integer
- **Trending Score** 0-100 (skala logaritmik) dan tier `Steady` / `Rising` / `Viral`
- Rekomendasi material (PLA / PETG) dan estimasi harga cetak (Rupiah)
- **Rekomendasi hybrid**: 65% cosine similarity TF-IDF + 35% trending score, dengan filter budget
- Sinkronisasi otomatis berkala: simpan CSV lokal dan push ke API

## Struktur Proyek

```
ARS-DesainTrending/
├── data/
│   ├── makerworld_scrape.csv
│   └── data_dictionary.md
├── notebook/
├── script/
│   ├── auto_sync_makerworld.py
│   └── makerworld_engine.py
├── requirements.txt
└── readme.md
```

## Instalasi

Butuh **Python 3.10+**.

```bash
git clone <url-repo-kalian>
cd ARS-DesainTrending

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Cara Pakai

### 1. Scraping + sinkronisasi otomatis

Jalankan dari folder root proyek:

```bash
python script/auto_sync_makerworld.py
```

- Browser Chromium terbuka (**non-headless**, agar lolos Cloudflare). Jika muncul verifikasi manusia, klik manual.
- Skrip scroll hingga 20 kali atau sampai 200 desain terkumpul.
- Hasil bersih disimpan ke `data/makerworld_scrape.csv`, lalu di-POST ke `AI_SYNC_ENDPOINT`.
- Siklus berulang tiap `SYNC_INTERVAL_MINUTES`. Hentikan dengan `Ctrl+C`.

### 2. Rekomendasi desain dari CSV

Dari root proyek (atau dari dalam `notebook/`, ganti path sesuai lokasi):

```python
import sys
import pandas as pd

sys.path.append("script")       # di notebook: sys.path.append("../script")
from makerworld_engine import recommend_designs

df = pd.read_csv("data/makerworld_scrape.csv")   # di notebook: "../data/makerworld_scrape.csv"
hasil = recommend_designs(df, query="phone holder", max_budget_idr=40000, top_k=5)
for d in hasil:
    print(d["title"], d["recommended_material"], d["est_price_idr"], d["trending_score"])
```

Tanpa `query`, hasilnya adalah desain teratas berdasarkan trending score.

## Konfigurasi

Atur di bagian atas `script/auto_sync_makerworld.py`:

| Variabel                | Fungsi                                           |
| ----------------------- | ------------------------------------------------ |
| `AI_SYNC_ENDPOINT`      | URL endpoint API Tim AI (`/api/sync-makerworld`) |
| `SYNC_SECRET_KEY`       | Dikirim lewat header `X-Sync-Key`                |
| `SYNC_INTERVAL_MINUTES` | Jeda antar siklus scraping                       |

Format payload yang dikirim:

```json
{
  "updated_at": "2026-12-12 10:00:00",
  "records": [
    { "design_id": "MW-3749214", "title": "...", "trending_score": 100.0 }
  ]
}
```

## Cara Kerja Skor

```
raw_eng        = downloads + 2.5 * likes + 4 * makes_count
trending_score = 100 * (log1p(raw_eng) - min) / (max - min)
match_score    = 0.65 * cosine_sim(query, search_corpus) + 0.35 * (trending_score / 100)
```

Tier: `Steady` (<=40), `Rising` (40-75), `Viral` (>75). Detail kolom ada di [`data/DATA_DICTIONARY.md`](data/DATA_DICTIONARY.md).

## Keterbatasan

- `est_filament_gram` memakai **angka acak** (20-130 g) bila MakerWorld tidak memberi data berat, sehingga `est_price_idr` hanyalah simulasi.
- `category` sering jatuh ke `General` karena field kategori tidak selalu ada di respons.
- Trending score relatif terhadap batch scraping, bukan nilai absolut.
- Struktur JSON/HTML MakerWorld bisa berubah sewaktu-waktu dan merusak scraper.

## Tech Stack

Python, Playwright, pandas, NumPy, scikit-learn, requests.

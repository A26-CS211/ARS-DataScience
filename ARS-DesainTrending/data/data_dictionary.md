# Kamus Data: `makerworld_scrape.csv`

Hasil scraping halaman *hot score* MakerWorld, sudah dibersihkan dan diberi skor oleh
`clean_and_score_designs()` di `makerworld_engine.py`. Snapshot saat ini: **180 baris, 15 kolom**, satu baris per desain (tanpa duplikat `design_id`).

| Kolom | Tipe | Sumber | Keterangan |
|---|---|---|---|
| `design_id` | str | scraping | ID unik, format `MW-<id MakerWorld>` |
| `title` | str | scraping | Judul desain |
| `category` | str | scraping | Kategori; diisi `General` jika tidak tersedia |
| `tags` | str | scraping | Tag dipisah koma; jika kosong diisi judul |
| `downloads` | int | scraping | Jumlah unduhan |
| `likes` | int | scraping | Jumlah like |
| `makes_count` | int | scraping | Jumlah orang yang sudah mencetak (makes) |
| `est_filament_gram` | float | scraping / estimasi | Berat filamen (gram). Jika metadata 0, diisi **angka acak 20-130 g** (seed 42) |
| `thumbnail_url` | str | scraping | URL gambar sampul (hanya yang diawali `http`) |
| `source_url` | str | scraping | Link halaman desain di MakerWorld |
| `recommended_material` | str | hasil olahan | `PETG` jika judul/tag mengandung kata kunci mekanis (bracket, mount, holder, gear, clamp, hook, adapter, case, tool, outdoor), selain itu `PLA` |
| `est_price_idr` | float | hasil olahan | `est_filament_gram x 450`, dibulatkan ke ratusan (Rupiah) |
| `trending_score` | float | hasil olahan | Skor 0-100: `log1p(downloads + 2.5*likes + 4*makes_count)` lalu di-min-max |
| `trend_tier` | str | hasil olahan | `Steady` (<=40), `Rising` (40-75), `Viral` (>75) |
| `search_corpus` | str | hasil olahan | `title + category + tags`, dipakai untuk TF-IDF pada rekomendasi |

## Ringkasan snapshot

| | |
|---|---|
| Jumlah desain | 180 |
| Rata-rata downloads / likes / makes | 176.5 / 115.2 / 64.0 |
| Tier | Rising 98, Steady 69, Viral 13 |
| Material | PLA 138, PETG 42 |

## Catatan kualitas data

- `category` di snapshot ini **seluruhnya `General`**, jadi belum informatif. Respons JSON MakerWorld sepertinya tidak membawa field kategori yang dibaca kode.
- `est_filament_gram` (dan otomatis `est_price_idr`) pada snapshot ini terlihat **hasil simulasi acak**, bukan berat asli. Jangan dipakai sebagai harga cetak sungguhan.
- `trending_score` bersifat **relatif** terhadap batch yang di-scrape (min-max), jadi nilainya berubah tiap sinkronisasi.

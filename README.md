# ARS Data Science: Data untuk Rekomendasi Part Server

Bagian Data Science capstone Asah 2026, tim **A26-CS211**, untuk UMKM **PT Andalan Rapih Sejahtera (ARS)**.

Fitur AI tim: **rekomendasi part server berdasarkan kebutuhan yang dijelaskan client** di halaman konsultasi website ARS.
Folder ini berisi semua data yang disiapkan tim data untuk diolah tim AI.

> ARS tidak menjual hardware (lihat PRD). Rekomendasi adalah daftar part yang dibeli client sendiri; ARS menyediakan jasa perakitan dan instalasi.
> Tarif cetak 3D Rp450/gram tidak terkait dengan fitur ini dan tidak diubah.

## 1. Masalah dan peran data

Client menjelaskan kebutuhan dengan bahasa sehari-hari ("server buat 20 karyawan, data 6 TB, budget 40 juta").
Konsultan harus menerjemahkannya menjadi part yang **cocok satu sama lain** dan **masuk budget**.
Tim data menyiapkan tiga hal:

1. **Katalog part**: 114 part server dalam 12 kategori, dengan spesifikasi dan harga perkiraan.
2. **Aturan kompatibilitas**: 17 aturan wajib + 4 saran, ditulis sebagai tabel dan sebagai kode yang bisa dipanggil.
3. **Contoh permintaan berlabel**: 1.200 teks kebutuhan client berbahasa Indonesia, masing-masing dengan label kebutuhan terstruktur dan label konfigurasi rekomendasi.

## 2. Pertanyaan bisnis

1. Kebutuhan server apa yang paling sering diminta, dan berapa kisaran biayanya?
2. Seberapa sering budget client tidak cukup, dan pada kebutuhan apa?
3. Komponen apa yang paling menentukan total harga?
4. Apakah cara sederhana (kata kunci + regex) cukup untuk membaca kebutuhan dari teks, atau perlu model AI?

Jawabannya ada di notebook bagian 4 dan 6.

## 3. Isi folder

| Path | Isi |
|---|---|
| `data/processed/parts_catalog.csv` | Katalog part (bersih) |
| `data/processed/compatibility_rules.csv` | Daftar aturan kompatibilitas |
| `data/processed/client_requests.csv` | Teks permintaan client + `split` train/val/test |
| `data/processed/request_labels.csv` | Label kebutuhan terstruktur (target ekstraksi dari teks) |
| `data/processed/recommendations.csv` | Label rekomendasi: status budget, tier, total harga, spesifikasi target, penjelasan |
| `data/processed/recommendation_items.csv` | Isi setiap konfigurasi (part + jumlah + harga) |
| `data/processed/training_pairs.jsonl` | Pasangan input teks → output JSON, siap untuk LLM |
| `data/raw/*.csv` | Data mentah "kotor" untuk latihan cleaning |
| `notebooks/01_eda_pembersihan_validasi.ipynb` | Gathering, assessing, cleaning, EDA, jawaban pertanyaan bisnis, validasi |
| `scripts/catalog.py` | Sumber katalog (spesifikasi & harga) |
| `scripts/compatibility.py` | Pemeriksa kompatibilitas `check_config()` |
| `scripts/recommender.py` | Recommender berbasis aturan (pembuat label, juga baseline) |
| `scripts/text_baseline.py` | Baseline ekstraksi kebutuhan dengan kata kunci/regex |
| `scripts/generate_dataset.py` | Membangun ulang seluruh dataset (seed tetap) |
| `docs/data_dictionary.md` | **Kamus data** lengkap semua file |
| `docs/asumsi_sizing.md` | Asumsi sizing (core, RAM, storage, VRAM) dan aturan pemilihan part |

## 4. Ringkasan data

| | Jumlah |
|---|---|
| Part di katalog | 114 (CPU 18, motherboard 12, RAM 10, storage 20, chassis 12, cooler 10, GPU 8, NIC 6, PSU 6, UPS 5, HBA 4, kabinet rak 3) |
| Permintaan client | 1.200 (train 840, val 180, test 180) |
| Jenis kebutuhan | 10 + `perlu_klarifikasi` + `di_luar_cakupan` |
| Status | sesuai budget 736, budget kurang 243, budget tidak disebut 165, perlu klarifikasi 28, di luar cakupan 24, tidak ditemukan 4 |
| Konfigurasi berlabel | 1.144 (10.461 baris item), **0 pelanggaran aturan wajib** |

Contoh:

> *"Halo kak, aku dari gudang. Butuh server NVR utk 8 kamera, rekaman disimpan minimal 30 hari. Server harus nyala 24 jam tanpa henti. Plafon anggaran 35 jt rupiah. Enaknya rakit apa ya?"*

→ `use_case=cctv_nvr, cameras=8, retention_days=30, uptime=24x7, budget_idr=35000000` → konfigurasi + status budget + penjelasan.

## 5. Cara tim AI memakai data ini

Alur yang disarankan:

```
teks client ──► [1] ekstraksi kebutuhan ──► JSON kebutuhan ──► [2] pemilihan part ──► [3] cek kompatibilitas ──► jawaban chatbot
               (model AI / LLM)            (kolom request_labels)  (katalog + recommender)   (compatibility.py)
```

1. **Ekstraksi kebutuhan (tugas AI utama).** Input `client_requests.request_text`, target kolom `request_labels.csv`. Pilihan: klasifikasi teks (`use_case`) + NER/regex (angka), atau LLM dengan output JSON (contoh di `training_pairs.jsonl`). Baseline yang harus dikalahkan: `text_baseline.py` (±93% akurasi `use_case`).
2. **Pemilihan part.** Masukkan JSON kebutuhan ke `recommender.recommend(req, catalog)`, atau buat model ranking/LLM yang memilih `part_id` dari katalog. Label pembanding: `recommendation_items.csv`.
3. **Guard kompatibilitas (wajib).** Setiap konfigurasi dari model harus lolos `compatibility.check_config()` sebelum ditampilkan. Jangan biarkan LLM mengarang part di luar katalog.
4. **Jawaban.** Kolom `explanation` adalah contoh gaya jawaban. Untuk `perlu_klarifikasi`, chatbot bertanya balik; untuk `di_luar_cakupan` dan `tidak_ditemukan`, arahkan ke WhatsApp ARS.

Contoh pemakaian di Python:

```python
import sys, pandas as pd
sys.path.insert(0, "scripts")
import recommender, compatibility
cat = pd.read_csv("data/processed/parts_catalog.csv")
req = dict(use_case="file_server", num_users=20, storage_tb=6, uptime="standar", budget_idr=40_000_000)
res = recommender.recommend(req, cat)
print(res["status"], res["tier"], res["total_price_idr"], res["config"])
print(compatibility.check_config(res["config"], cat.set_index("part_id")))   # ([], []) = lolos
```

**Metrik yang disarankan:** akurasi/F1 `use_case`; error absolut budget, jumlah user, dan kapasitas; persentase rekomendasi lolos kompatibilitas (target 100%); persentase rekomendasi masuk budget; selisih harga terhadap label. Evaluasi akhir hanya di `split == "test"`.

## 6. Sumber data dan keterbatasan (wajib disebut saat presentasi)

| Data | Sumber | Status |
|---|---|---|
| Daftar part & spesifikasi | Datasheet/halaman produk pabrikan (Intel, AMD, Supermicro, ASRock Rack, Samsung, Micron, Kingston, WD, Seagate, Toshiba, NVIDIA, Broadcom, APC, dll.) | Nyata, beberapa nilai disederhanakan (mis. jumlah port, tinggi cooler) |
| Harga | **Perkiraan** pasar Indonesia Desember 2026, dari pantauan marketplace (mis. Tokopedia) dan berita kenaikan harga RAM/SSD 2026 ([CNBC Indonesia](https://www.cnbcindonesia.com/tech/20260202120515-37-707315/pedagang-itc-takut-jualan-harga-ram-sudah-naik-gila-gilaan), [TrendForce via I-Connect007](https://iconnect007.com/article/151792/ai-server-demand-drives-4q26-memory-price-increases-consumer-pressure-persists/151789/design), [The Register](https://www.theregister.com/2026/01/14/dram_infrastructure_costs/)) | Perkiraan, **wajib dicek ulang** sebelum dipakai untuk penawaran |
| Aturan kompatibilitas | Disusun tim dari spesifikasi teknis umum (socket, tipe RAM, bay, daya) | Buatan tim |
| Teks permintaan client | **Sintetis**: template + variasi gaya bahasa (formal/santai/singkat), dibuat `generate_dataset.py` | Sintetis |
| Label rekomendasi | **Sintetis**: hasil recommender berbasis aturan dengan asumsi di `docs/asumsi_sizing.md` | Sintetis, belum divalidasi ARS |

Mengapa sintetis: belum ada data percakapan konsultasi ARS yang bisa dipakai, dan tidak ada dataset publik berbahasa Indonesia untuk rekomendasi part server.
Konsekuensinya, akurasi model pada data ini akan terlihat tinggi karena teksnya berpola. Sebelum dipakai ke client asli:

1. Perbarui harga katalog (kolom `price_checked`).
2. Minta pemilik/teknisi ARS memeriksa 30–50 rekomendasi dan mengoreksi asumsi sizing.
3. Tambahkan percakapan konsultasi asli (dengan izin, tanpa data pribadi) ke data latih dan uji.

## 7. Menjalankan ulang

```bash
pip install -r requirements.txt
python scripts/generate_dataset.py          # ±5 menit, membangun ulang data/processed & data/raw
jupyter notebook notebooks/01_eda_pembersihan_validasi.ipynb
```

Untuk mengubah harga/menambah part: edit `scripts/catalog.py`, lalu jalankan ulang `generate_dataset.py`.

# Kamus Data

Semua harga dalam Rupiah (integer). Nilai kosong berarti kolom tidak berlaku untuk baris tersebut.

## 1. `parts_catalog.csv` (114 part, 12 kategori)

Tabel lebar: satu baris per part, kolom spesifikasi hanya terisi untuk kategori yang relevan.

| Kolom | Berlaku untuk | Arti |
|---|---|---|
| `part_id` | semua | ID unik, awalan menunjukkan kategori (CPU-, MB-, RAM-, STO-, PSU-, CHS-, COL-, NIC-, HBA-, GPU-, UPS-, RCK-) |
| `category` | semua | cpu, motherboard, ram, storage, psu, chassis, cooler, nic, hba_raid, gpu, ups, rack_cabinet |
| `brand`, `model` | semua | Merek dan model |
| `condition` | semua | `baru` / `bekas` |
| `grade` | semua | `enterprise` / `prosumer` / `consumer` |
| `price_idr` | semua | Harga perkiraan per unit |
| `socket` | cpu, motherboard, cooler | Socket CPU. Untuk cooler berisi daftar socket dipisah `|` |
| `memory_type` | cpu, motherboard, ram | `DDR4_RDIMM`, `DDR5_UDIMM_ECC`, `DDR5_RDIMM` |
| `cores`, `threads`, `base_ghz`, `boost_ghz` | cpu | Jumlah core/thread dan clock |
| `tdp_w` | cpu, storage, nic, hba_raid, gpu | Daya (watt) untuk menghitung beban PSU/UPS |
| `memory_slots`, `max_memory_gb` | motherboard | Jumlah slot RAM dan kapasitas maksimum |
| `module_gb` | ram | Kapasitas per keping |
| `form_factor` | motherboard, psu, chassis | Ukuran board (mATX/ATX/EATX). Untuk chassis: daftar ukuran yang muat, dipisah `|` |
| `cpu_count_supported` | motherboard | Jumlah socket CPU (1 atau 2) |
| `sata_ports`, `m2_slots`, `u2_ports`, `pcie_slots` | motherboard | Jumlah port/slot |
| `onboard_nic_gbps` | motherboard | Kecepatan LAN bawaan (1 atau 10 Gbps) |
| `ipmi` | motherboard | Ada remote management (IPMI/BMC) |
| `storage_type`, `interface`, `drive_form` | storage | HDD/SSD; SATA/SAS/NVMe; 3.5/2.5/M.2/U.2 |
| `capacity_gb` | storage | Kapasitas (GB, desimal) |
| `plp` | storage | SSD dengan power-loss protection (kelas enterprise) |
| `workload_rating` | storage | `nas`, `surveillance`, `enterprise`, `consumer` |
| `wattage`, `efficiency` | psu | Daya dan sertifikasi 80+ |
| `chassis_type`, `rack_units` | chassis | `tower`/`rack`, tinggi dalam U (0 untuk tower). `rack_units` juga dipakai rack_cabinet |
| `bays_35`, `bays_25` | chassis | Jumlah bay drive 3.5" dan 2.5" |
| `psu_included_w`, `psu_redundant` | chassis | Daya PSU bawaan (0 = tidak ada) dan apakah redundan |
| `max_cooler_height_mm` | chassis | Tinggi cooler maksimum |
| `gpu_support`, `max_gpu_length_mm`, `max_gpus` | chassis | `none`/`low_profile`/`full_height`, panjang dan jumlah GPU maksimum |
| `cooler_height_mm` | cooler | Tinggi cooler |
| `nic_speed_gbps`, `nic_ports`, `nic_port_type` | nic | Kecepatan, jumlah port, jenis port (RJ45/SFP+/SFP28/QSFP56) |
| `low_profile` | nic, hba_raid, gpu | Kartu muat di chassis low-profile (2U) |
| `hba_ports`, `raid_hw` | hba_raid | Jumlah port drive, apakah hardware RAID |
| `vram_gb`, `gpu_length_mm`, `gpu_slot_width`, `gpu_cooling` | gpu | VRAM, panjang, lebar slot, aktif/pasif |
| `ups_va`, `ups_watt`, `rack_mountable` | ups | Kapasitas UPS |
| `price_source`, `price_checked` | semua | Asal harga dan tanggal pengecekan |

## 2. `compatibility_rules.csv`

| Kolom | Arti |
|---|---|
| `rule_id` | R01–R17 aturan wajib, S01–S04 saran |
| `jenis` | `wajib` (konfigurasi tidak valid jika dilanggar) / `saran` (peringatan) |
| `kategori` | Bagian yang diperiksa |
| `deskripsi` | Penjelasan aturan. Implementasinya ada di `scripts/compatibility.py` |

## 3. `client_requests.csv` (1.200 baris), input teks

| Kolom | Arti |
|---|---|
| `request_id` | ID permintaan (REQ-00001 …) |
| `request_text` | Deskripsi kebutuhan dari client, bahasa Indonesia (formal, santai, atau singkat) |
| `channel` | `web_chat`, `whatsapp`, `form_konsultasi` |
| `split` | `train` / `val` / `test` (70/15/15, dibagi rata per `use_case`) |

## 4. `request_labels.csv`, label kebutuhan terstruktur (target ekstraksi)

| Kolom | Tipe | Arti |
|---|---|---|
| `request_id`, `split` | teks | Sama dengan di atas |
| `use_case` | kategori | `file_server`, `backup_server`, `web_hosting`, `database_erp`, `virtualization`, `ai_ml`, `cctv_nvr`, `game_server`, `ad_email`, `dev_ci`, `di_luar_cakupan`, `perlu_klarifikasi` |
| `sector` | teks | Jenis usaha client |
| `style` | kategori | Gaya bahasa teks (formal/santai/singkat) |
| `num_users` | int | Jumlah user (file server, database, domain/email) |
| `visitors_per_day` | int | Pengunjung web per hari (web_hosting) |
| `vm_count` | int | Jumlah VM (virtualization) |
| `cameras`, `retention_days` | int | Jumlah kamera dan lama simpan rekaman (cctv_nvr) |
| `model_params_b`, `ai_task` | int, kategori | Ukuran model AI (miliar parameter) dan `inferensi`/`fine_tuning` |
| `players` | int | Jumlah pemain (game_server) |
| `devs` | int | Jumlah developer (dev_ci) |
| `storage_tb` | float | Kapasitas data yang disebut client (TB) |
| `budget_idr` | float | Budget (Rupiah). Jika client menyebut rentang, diisi batas atas. Kosong = tidak disebut |
| `budget_is_range` | bool | Budget disebut sebagai rentang |
| `uptime` | kategori | `24x7` (harus nyala terus) / `standar` |
| `form_pref` | kategori | `tower` / `rack` / kosong (tidak disebut) |
| `has_rack` | bool | Client sudah punya rak (kosong = tidak disebut) |
| `noise_sensitive` | bool | Minta server senyap |
| `allow_used` | bool | Client mengizinkan part bekas |

## 5. `recommendations.csv`, label rekomendasi (1 baris per permintaan)

| Kolom | Arti |
|---|---|
| `status` | `sesuai_budget`, `budget_kurang` (versi paling hemat pun melebihi budget), `budget_tidak_disebut`, `tidak_ditemukan` (tidak ada konfigurasi yang memenuhi batasan), `perlu_klarifikasi`, `di_luar_cakupan` |
| `tier` | `seimbang` (ada ruang tumbuh ±40%) atau `hemat` (pas kebutuhan) |
| `total_price_idr` | Total harga konfigurasi |
| `budget_idr`, `budget_gap_idr` | Budget dan selisihnya (positif = sisa, negatif = kurang) |
| `est_load_w` | Perkiraan beban listrik (watt) |
| `min_cores`, `min_ram_gb`, `gpu_vram_gb`, `data_tb_target` | Spesifikasi target hasil sizing |
| `storage_layout` | Susunan drive dan level RAID |
| `n_parts` | Jumlah unit part |
| `compat_errors` | Jumlah pelanggaran aturan wajib (selalu 0) |
| `warnings` | Peringatan aturan saran (mis. PSU tidak redundan untuk 24x7 karena client minta tower) |
| `explanation` | Penjelasan rekomendasi dalam bahasa Indonesia (bisa jadi contoh jawaban chatbot) |

## 6. `recommendation_items.csv`, isi konfigurasi (format panjang)

`request_id`, `part_id`, `category`, `brand`, `model`, `qty`, `unit_price_idr`, `subtotal_idr`.

## 7. `training_pairs.jsonl`

Satu baris JSON per permintaan: `request_id`, `split`, `input` (teks client), `output` (status, kebutuhan terstruktur, tier, total harga, daftar `part_id` + `qty`, penjelasan). Siap dipakai untuk fine-tuning, few-shot prompt, atau evaluasi LLM.

## 8. Data mentah (`data/raw/`)

`parts_catalog_raw.csv` dan `client_requests_raw.csv` sengaja dibuat "kotor" (duplikat, format harga campur, kategori tidak seragam, teks kosong/spam, entitas HTML) untuk menunjukkan proses cleaning di notebook.

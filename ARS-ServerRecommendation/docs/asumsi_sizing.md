# Asumsi Sizing dan Pemilihan Part

Aturan ini dipakai `scripts/recommender.py` untuk membuat label. Semua angka adalah **asumsi tim** berdasarkan praktik umum, belum divalidasi oleh ARS. Silakan diubah jika ARS punya patokan sendiri.

## Spesifikasi target per kebutuhan (tier hemat)

| Kebutuhan | Core minimal | RAM minimal | Storage data | Lainnya |
|---|---|---|---|---|
| File server | 4 | 16 GB (≤25 user), 32 GB (≤100), 64 GB | Sesuai permintaan; HDD NAS, SSD jika ≤2 TB | 10 GbE jika >50 user |
| Backup server | 4 | max(16 GB, 1 GB per TB data) | Sesuai permintaan, HDD | 10 GbE jika >40 TB |
| Web hosting | 4 + 2 per 10.000 pengunjung/hari | 16 GB + 8 GB per 20.000 pengunjung | SSD NVMe | |
| Database / ERP | max(4, user/8) | max(16 GB, 1 GB per user) | SSD NVMe | OS selalu mirror; 10 GbE jika >100 user |
| Virtualisasi | max(8, jumlah VM) | 16 GB + 8 GB per VM | max(permintaan, 0,15 TB per VM), NVMe | 10 GbE jika >10 VM |
| AI / GPU | 8 (≤14B), 16 (>14B) | max(32 GB, 2× VRAM) | min 2 TB NVMe | VRAM = 0,7 GB × param + 4 (inferensi 4-bit), 1,5 GB × param + 6 (fine-tuning QLoRA) |
| CCTV / NVR | 4 (+2 per 32 kamera) | 16 GB (≤32 kamera), 32 GB | kamera × hari × 43,2 GB (1080p H.265 ±4 Mbps) | HDD surveillance |
| Game server | 4 + 1 per 20 pemain | max(16 GB, 8 + pemain/4) | min 0,5 TB NVMe | CPU boost ≥5,0 GHz |
| Domain & email | 4 | 16 GB + 4 GB per 25 user | 10 GB per user, SSD | OS mirror |
| Dev / CI | max(8, jumlah developer) | 32 GB + 2 GB per developer | min 1 TB NVMe | 10 GbE jika >20 developer |

**Tier seimbang** = core & RAM × 1,4 dan storage × 1,3 (ruang tumbuh).

## Aturan pemilihan

1. **Layout RAID.** HDD: 1 drive data → RAID1 (2 drive); 2–3 → RAID5 (+1); ≥4 → RAID6 (+2). SSD: RAID1 atau RAID10.
2. **Drive OS.** 24x7, database, domain/email: 2× SSD SATA enterprise RAID1. Selain itu 1 SSD (M.2 jika slot tersedia; SSD consumer hanya di tier hemat non-24x7).
3. **Bentuk chassis.** Pakai preferensi client. Jika tidak disebut: rack bila client punya rak atau butuh 24x7 (PSU redundan), selain itu tower. Bila tower tidak cukup (GPU besar/banyak drive), dicoba rack.
4. **Kabinet rak** (Standing 20U) ditambahkan jika chassis rack tetapi client tidak menyebut sudah punya rak.
5. **PSU** ≥125% beban perkiraan; **UPS** ≥110% beban. Tier seimbang/24x7 memakai Smart-UPS.
6. **Part bekas** hanya dipilih jika client mengizinkan.
7. Dari semua kombinasi yang lolos aturan wajib, dipilih **total harga termurah**.
8. **Status budget:** tier seimbang jika masuk budget, jika tidak tier hemat, jika masih tidak masuk → `budget_kurang` (tetap ditampilkan versi hemat dan selisihnya).

## Beban listrik

Beban = 60 W (board, kipas, BMC) + 5 W per keping RAM + TDP CPU, GPU, drive, NIC, dan HBA.

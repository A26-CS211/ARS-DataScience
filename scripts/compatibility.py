"""Pemeriksa kompatibilitas konfigurasi server.

Konfigurasi = list of (part_id, qty). Dipakai untuk:
- memvalidasi label rekomendasi di dataset,
- dipakai ulang tim AI sebagai "guard": setiap rekomendasi model/LLM
  harus lolos check_config() sebelum ditampilkan ke client.
Aturan lengkap (beserta penjelasan) ada di data/processed/compatibility_rules.csv.
"""
import math
import pandas as pd

BASE_LOAD_W = 60          # motherboard, kipas, BMC
RAM_W_PER_MODULE = 5
PSU_HEADROOM = 1.25       # PSU >= 125% beban perkiraan
UPS_HEADROOM = 1.10

RULES = [
    # rule_id, jenis, kategori, deskripsi
    ("R01", "wajib", "cpu-motherboard", "Socket CPU harus sama dengan socket motherboard."),
    ("R02", "wajib", "cpu-motherboard", "Jumlah CPU tidak boleh melebihi jumlah socket motherboard; CPU ganda harus model yang sama."),
    ("R03", "wajib", "ram-motherboard", "Tipe RAM (DDR4 RDIMM / DDR5 ECC UDIMM / DDR5 RDIMM) harus sama dengan yang didukung motherboard."),
    ("R04", "wajib", "ram-motherboard", "Jumlah keping RAM <= slot aktif dan total kapasitas <= kapasitas maksimum (pada board 2 socket dengan 1 CPU, slot & kapasitas dihitung separuh)."),
    ("R05", "wajib", "ram", "Gunakan satu jenis modul RAM (kapasitas & tipe sama) dalam satu server."),
    ("R06", "wajib", "motherboard-chassis", "Form factor motherboard (mATX/ATX/EATX) harus didukung chassis."),
    ("R07", "wajib", "cooler", "Cooler harus mendukung socket CPU, jumlahnya sama dengan jumlah CPU, dan tingginya <= batas tinggi cooler chassis."),
    ("R08", "wajib", "storage-chassis", "Jumlah drive 3.5\" <= bay 3.5\"; drive 2.5\" <= bay 2.5\" + bay 3.5\" yang tersisa."),
    ("R09", "wajib", "storage-motherboard", "Jumlah SSD M.2 <= slot M.2 motherboard; SSD U.2 <= port U.2 motherboard."),
    ("R10", "wajib", "storage-controller", "Drive SATA melebihi port SATA motherboard dan semua drive SAS harus ditangani kartu HBA/RAID dengan port cukup."),
    ("R11", "wajib", "pcie", "Total slot PCIe terpakai (lebar GPU + NIC + HBA) <= slot PCIe motherboard; chassis 1U maksimal 1 kartu tambahan."),
    ("R12", "wajib", "gpu-chassis", "GPU harus didukung chassis: tidak ada GPU di chassis tanpa dukungan GPU, chassis low-profile hanya GPU low-profile, panjang & jumlah GPU dalam batas."),
    ("R13", "wajib", "gpu-chassis", "GPU pasif (Tesla T4, L4, L40S) hanya di chassis rack dengan aliran udara server."),
    ("R14", "wajib", "psu", "Chassis dengan PSU bawaan tidak memakai PSU terpisah; chassis tanpa PSU wajib 1 PSU ATX. Daya PSU >= 125% beban perkiraan."),
    ("R15", "wajib", "ups", "Jika UPS disertakan, daya UPS (watt) >= 110% beban perkiraan."),
    ("R16", "wajib", "rack", "Kabinet rak hanya untuk chassis rack, dan kapasitas U kabinet cukup untuk server + UPS rack."),
    ("R17", "wajib", "kelengkapan", "Konfigurasi minimal berisi CPU, motherboard, RAM, chassis, cooler, dan >= 1 storage."),
    ("S01", "saran", "keandalan", "Untuk operasional 24x7: PSU redundan, drive OS mirror (RAID1), dan SSD kelas enterprise (dengan PLP)."),
    ("S02", "saran", "keandalan", "Data penting disimpan di RAID (RAID1/5/6/10), bukan satu drive."),
    ("S03", "saran", "kondisi", "Part bekas hanya direkomendasikan jika client mengizinkan."),
    ("S04", "saran", "storage", "CCTV/NVR memakai HDD kelas surveillance; database & VM memakai SSD."),
]


def rules_frame():
    return pd.DataFrame(RULES, columns=["rule_id", "jenis", "kategori", "deskripsi"])


def _expand(config, cat):
    items = []
    for pid, qty in config:
        row = cat.loc[pid]
        items.append((row, int(qty)))
    return items


def estimate_load_w(config, cat):
    load = BASE_LOAD_W
    for row, q in _expand(config, cat):
        if row.category in ("cpu", "gpu", "storage", "nic", "hba_raid"):
            load += (row.tdp_w if pd.notna(row.tdp_w) else 0) * q
        elif row.category == "ram":
            load += RAM_W_PER_MODULE * q
    return int(load)


def check_config(config, cat, uptime=None, allow_used=None):
    """Kembalikan (errors, warnings): list of (rule_id, pesan). cat di-index part_id."""
    err, warn = [], []
    items = _expand(config, cat)
    by = {}
    for row, q in items:
        by.setdefault(row.category, []).append((row, q))
    get1 = lambda c: by.get(c, [(None, 0)])[0]

    for c in ("cpu", "motherboard", "ram", "chassis", "cooler", "storage"):
        if c not in by:
            err.append(("R17", f"kategori {c} tidak ada"))
    if err:
        return err, warn
    cpu, ncpu = get1("cpu")
    mb, _ = get1("motherboard")
    ch, _ = get1("chassis")
    if len(by["cpu"]) > 1:
        err.append(("R02", "CPU ganda harus model yang sama"))
    if cpu.socket != mb.socket:
        err.append(("R01", f"socket CPU {cpu.socket} != motherboard {mb.socket}"))
    if ncpu > mb.cpu_count_supported:
        err.append(("R02", f"{ncpu} CPU, motherboard hanya {int(mb.cpu_count_supported)} socket"))
    # RAM
    if len(by["ram"]) > 1:
        err.append(("R05", "lebih dari satu jenis modul RAM"))
    ram, nram = get1("ram")
    if ram.memory_type != mb.memory_type:
        err.append(("R03", f"RAM {ram.memory_type} tidak didukung motherboard ({mb.memory_type})"))
    frac = ncpu / mb.cpu_count_supported if mb.cpu_count_supported else 1
    slots = int(mb.memory_slots * frac)
    maxgb = mb.max_memory_gb * frac
    if nram > slots:
        err.append(("R04", f"{nram} keping RAM > {slots} slot aktif"))
    if nram * ram.module_gb > maxgb:
        err.append(("R04", f"total RAM {nram*ram.module_gb:.0f}GB > maksimum {maxgb:.0f}GB"))
    # chassis form factor
    if mb.form_factor not in str(ch.form_factor).split("|"):
        err.append(("R06", f"motherboard {mb.form_factor} tidak muat di chassis ({ch.form_factor})"))
    # cooler
    ncool = sum(q for _, q in by["cooler"])
    for co, q in by["cooler"]:
        if cpu.socket not in str(co.socket).split("|"):
            err.append(("R07", f"cooler {co.model} tidak mendukung {cpu.socket}"))
        if co.cooler_height_mm > ch.max_cooler_height_mm:
            err.append(("R07", f"tinggi cooler {co.cooler_height_mm:.0f}mm > batas chassis {ch.max_cooler_height_mm:.0f}mm"))
    if ncool != ncpu:
        err.append(("R07", f"jumlah cooler {ncool} != jumlah CPU {ncpu}"))
    # storage
    n35 = n25 = nm2 = nu2 = nsata = nsas = 0
    for s, q in by["storage"]:
        if s.drive_form == "3.5": n35 += q
        elif s.drive_form == "2.5": n25 += q
        elif s.drive_form == "M.2": nm2 += q
        elif s.drive_form == "U.2": nu2 += q
        if s.interface == "SATA": nsata += q
        if s.interface == "SAS": nsas += q
    if n35 > ch.bays_35:
        err.append(("R08", f"{n35} drive 3.5\" > {int(ch.bays_35)} bay"))
    if n25 > ch.bays_25 + max(0, ch.bays_35 - n35):
        err.append(("R08", f"{n25} drive 2.5\" tidak muat"))
    if nm2 > mb.m2_slots:
        err.append(("R09", f"{nm2} SSD M.2 > {int(mb.m2_slots)} slot"))
    if nu2 > mb.u2_ports:
        err.append(("R09", f"{nu2} SSD U.2 > {int(mb.u2_ports)} port"))
    hba_ports = sum(h.hba_ports * q for h, q in by.get("hba_raid", []))
    need_ports = nsas + max(0, nsata - mb.sata_ports)
    if need_ports > hba_ports:
        err.append(("R10", f"butuh {need_ports} port HBA tambahan, tersedia {int(hba_ports)}"))
    # pcie
    used = sum(g.gpu_slot_width * q for g, q in by.get("gpu", []))
    ncards_other = sum(q for _, q in by.get("nic", [])) + sum(q for _, q in by.get("hba_raid", []))
    used += ncards_other
    if used > mb.pcie_slots:
        err.append(("R11", f"slot PCIe terpakai {used:.0f} > {int(mb.pcie_slots)}"))
    if ch.rack_units == 1 and ncards_other + sum(q for _, q in by.get("gpu", [])) > 1:
        err.append(("R11", "chassis 1U hanya muat 1 kartu tambahan"))
    # gpu
    ngpu = sum(q for _, q in by.get("gpu", []))
    for g, q in by.get("gpu", []):
        if ch.gpu_support == "none":
            err.append(("R12", "chassis tidak mendukung GPU"))
        elif ch.gpu_support == "low_profile" and not g.low_profile:
            err.append(("R12", f"{g.model} bukan low-profile"))
        if g.gpu_length_mm > ch.max_gpu_length_mm:
            err.append(("R12", f"panjang GPU {g.gpu_length_mm:.0f}mm > {ch.max_gpu_length_mm:.0f}mm"))
        if g.gpu_cooling == "passive" and ch.chassis_type != "rack":
            err.append(("R13", f"{g.model} pasif butuh chassis rack"))
    if ngpu > (ch.max_gpus if pd.notna(ch.max_gpus) else 0):
        err.append(("R12", f"{ngpu} GPU > batas chassis {int(ch.max_gpus)}"))
    # psu
    load = estimate_load_w(config, cat)
    psus = by.get("psu", [])
    if ch.psu_included_w > 0:
        if psus:
            err.append(("R14", "chassis sudah ada PSU bawaan"))
        cap = ch.psu_included_w
    else:
        if sum(q for _, q in psus) != 1:
            err.append(("R14", "chassis tanpa PSU butuh tepat 1 PSU ATX"))
        cap = psus[0][0].wattage if psus else 0
    if cap < PSU_HEADROOM * load:
        err.append(("R14", f"daya PSU {cap:.0f}W < {PSU_HEADROOM*load:.0f}W (125% x {load}W)"))
    # ups
    for u, q in by.get("ups", []):
        if u.ups_watt * q < UPS_HEADROOM * load:
            err.append(("R15", f"UPS {u.ups_watt:.0f}W < {UPS_HEADROOM*load:.0f}W"))
    # rack
    for r, q in by.get("rack_cabinet", []):
        if ch.chassis_type != "rack":
            err.append(("R16", "kabinet rak untuk chassis tower"))
        need_u = ch.rack_units + sum(2 for u, _ in by.get("ups", []) if u.rack_mountable)
        if need_u > r.rack_units:
            err.append(("R16", f"butuh {need_u}U, kabinet {int(r.rack_units)}U"))
    # saran
    if uptime == "24x7":
        if not ch.psu_redundant:
            warn.append(("S01", "PSU tidak redundan untuk layanan 24x7"))
        if any(s.grade == "consumer" for s, _ in by["storage"]):
            warn.append(("S01", "SSD consumer dipakai di layanan 24x7"))
    if sum(q for _, q in by["storage"]) < 2:
        warn.append(("S02", "hanya 1 drive, tidak ada redundansi data"))
    if allow_used is False and any(r.condition == "bekas" for r, _ in items):
        warn.append(("S03", "ada part bekas padahal client tidak mengizinkan"))
    return err, warn


def config_price(config, cat):
    return int(sum(cat.loc[p].price_idr * q for p, q in config))

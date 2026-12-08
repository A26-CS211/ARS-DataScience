"""Katalog part server ARS (sumber kebenaran untuk data/processed/parts_catalog.csv).

Harga adalah PERKIRAAN pasar Indonesia per Desember 2026 (Rupiah), disusun dari
pengecekan harga marketplace & berita kenaikan harga RAM/SSD 2026. Harga wajib
dicek ulang sebelum dipakai untuk penawaran nyata. Spesifikasi diringkas dari
datasheet pabrikan; beberapa nilai disederhanakan agar aturan kompatibilitas mudah.
"""
import pandas as pd

PRICE_SOURCE = "estimasi_pasar_ID_des2026"
PRICE_CHECKED = "2026-12-08"
J = 1_000_000  # 1 juta rupiah


def _p(category, brand, model, price_juta, condition="baru", grade="enterprise", **kw):
    row = dict(category=category, brand=brand, model=model, condition=condition,
               grade=grade, price_idr=int(round(price_juta * J, -3)))
    row.update(kw)
    return row


def build_parts():
    P = []
    # ---------------- CPU ----------------
    cpu = lambda b, m, pr, sock, mem, c, t, base, boost, tdp, cond="baru", grade="enterprise": _p(
        "cpu", b, m, pr, cond, grade, socket=sock, memory_type=mem, cores=c, threads=t,
        base_ghz=base, boost_ghz=boost, tdp_w=tdp)
    P += [
        cpu("Intel", "Xeon E5-2680 v4", 0.45, "LGA2011-3", "DDR4_RDIMM", 14, 28, 2.4, 3.3, 120, "bekas"),
        cpu("Intel", "Xeon E5-2697 v4", 1.1, "LGA2011-3", "DDR4_RDIMM", 18, 36, 2.3, 3.6, 145, "bekas"),
        cpu("Intel", "Xeon E-2414", 3.6, "LGA1700", "DDR5_UDIMM_ECC", 4, 4, 2.6, 4.5, 55),
        cpu("Intel", "Xeon E-2436", 5.6, "LGA1700", "DDR5_UDIMM_ECC", 6, 12, 2.9, 5.0, 65),
        cpu("Intel", "Xeon E-2488", 10.8, "LGA1700", "DDR5_UDIMM_ECC", 8, 16, 3.2, 5.6, 95),
        cpu("AMD", "EPYC 4124P", 3.0, "AM5", "DDR5_UDIMM_ECC", 4, 8, 3.8, 5.1, 65),
        cpu("AMD", "EPYC 4244P", 4.7, "AM5", "DDR5_UDIMM_ECC", 6, 12, 3.8, 5.1, 65),
        cpu("AMD", "EPYC 4344P", 6.5, "AM5", "DDR5_UDIMM_ECC", 8, 16, 3.8, 5.3, 65),
        cpu("AMD", "EPYC 4464P", 8.0, "AM5", "DDR5_UDIMM_ECC", 12, 24, 3.7, 5.4, 65),
        cpu("AMD", "EPYC 4564P", 11.8, "AM5", "DDR5_UDIMM_ECC", 16, 32, 4.5, 5.7, 170),
        cpu("Intel", "Xeon Silver 4510", 10.8, "LGA4677", "DDR5_RDIMM", 12, 24, 2.4, 4.1, 150),
        cpu("Intel", "Xeon Silver 4514Y", 13.5, "LGA4677", "DDR5_RDIMM", 16, 32, 2.0, 3.4, 150),
        cpu("Intel", "Xeon Gold 6526Y", 25.0, "LGA4677", "DDR5_RDIMM", 16, 32, 2.8, 3.9, 195),
        cpu("Intel", "Xeon Gold 6538Y+", 50.0, "LGA4677", "DDR5_RDIMM", 32, 64, 2.2, 4.0, 225),
        cpu("AMD", "EPYC 9124", 18.5, "SP5", "DDR5_RDIMM", 16, 32, 3.0, 3.7, 200),
        cpu("AMD", "EPYC 9224", 29.0, "SP5", "DDR5_RDIMM", 24, 48, 2.5, 3.7, 200),
        cpu("AMD", "EPYC 9354", 54.0, "SP5", "DDR5_RDIMM", 32, 64, 3.25, 3.8, 280),
        cpu("AMD", "EPYC 9555", 88.0, "SP5", "DDR5_RDIMM", 64, 128, 3.2, 4.4, 360),
    ]
    # ---------------- Motherboard ----------------
    mb = lambda b, m, pr, sock, mem, slots, maxgb, ff, sata, m2, u2, pcie, nic, cpus=1, cond="baru", grade="enterprise", ipmi=True: _p(
        "motherboard", b, m, pr, cond, grade, socket=sock, memory_type=mem, memory_slots=slots,
        max_memory_gb=maxgb, form_factor=ff, sata_ports=sata, m2_slots=m2, u2_ports=u2,
        pcie_slots=pcie, onboard_nic_gbps=nic, cpu_count_supported=cpus, ipmi=ipmi)
    P += [
        mb("Huananzhi", "X99-F8", 1.9, "LGA2011-3", "DDR4_RDIMM", 8, 256, "ATX", 10, 1, 0, 3, 1, grade="consumer", ipmi=False),
        mb("Supermicro", "X10SRL-F", 3.6, "LGA2011-3", "DDR4_RDIMM", 8, 512, "ATX", 10, 0, 0, 7, 1, cond="bekas"),
        mb("Supermicro", "X10DRi", 4.8, "LGA2011-3", "DDR4_RDIMM", 16, 1024, "EATX", 10, 0, 0, 6, 1, cpus=2, cond="bekas"),
        mb("Supermicro", "X13SCL-F", 6.6, "LGA1700", "DDR5_UDIMM_ECC", 4, 128, "mATX", 4, 2, 0, 2, 1),
        mb("Supermicro", "X13SAE-F", 8.2, "LGA1700", "DDR5_UDIMM_ECC", 4, 128, "ATX", 8, 3, 0, 3, 1),
        mb("ASRock Rack", "B650D4U", 6.9, "AM5", "DDR5_UDIMM_ECC", 4, 192, "mATX", 4, 2, 0, 2, 1),
        mb("Supermicro", "H13SAE-MF", 7.7, "AM5", "DDR5_UDIMM_ECC", 4, 192, "ATX", 8, 2, 0, 3, 1),
        mb("ASRock Rack", "B650D4U-2L2T", 10.5, "AM5", "DDR5_UDIMM_ECC", 4, 192, "mATX", 4, 2, 0, 2, 10),
        mb("Supermicro", "X13SEI-F", 14.5, "LGA4677", "DDR5_RDIMM", 8, 2048, "ATX", 10, 2, 0, 5, 1),
        mb("Supermicro", "X13DEI", 23.0, "LGA4677", "DDR5_RDIMM", 16, 4096, "EATX", 10, 2, 0, 6, 1, cpus=2),
        mb("Supermicro", "H13SSL-N", 15.5, "SP5", "DDR5_RDIMM", 12, 3072, "EATX", 8, 2, 2, 5, 1),
        mb("ASRock Rack", "GENOAD8X-2T", 17.0, "SP5", "DDR5_RDIMM", 8, 2048, "ATX", 4, 2, 4, 6, 10),
    ]
    # ---------------- RAM ----------------
    ram = lambda b, m, pr, mem, gb, cond="baru": _p("ram", b, m, pr, cond, memory_type=mem, module_gb=gb)
    P += [
        ram("Samsung", "16GB DDR4-2400 RDIMM", 0.5, "DDR4_RDIMM", 16, "bekas"),
        ram("Samsung", "32GB DDR4-2666 RDIMM", 1.2, "DDR4_RDIMM", 32, "bekas"),
        ram("SK Hynix", "64GB DDR4-2933 RDIMM", 2.8, "DDR4_RDIMM", 64, "bekas"),
        ram("Kingston", "16GB DDR5-4800 ECC UDIMM (KSM48E40BS8KM)", 3.3, "DDR5_UDIMM_ECC", 16),
        ram("Kingston", "32GB DDR5-5600 ECC UDIMM (KSM56E46BD8KM)", 6.3, "DDR5_UDIMM_ECC", 32),
        ram("Micron", "48GB DDR5-5600 ECC UDIMM", 9.6, "DDR5_UDIMM_ECC", 48),
        ram("Samsung", "16GB DDR5-4800 RDIMM", 3.6, "DDR5_RDIMM", 16),
        ram("Micron", "32GB DDR5-5600 RDIMM", 6.9, "DDR5_RDIMM", 32),
        ram("Samsung", "64GB DDR5-5600 RDIMM", 14.2, "DDR5_RDIMM", 64),
        ram("SK Hynix", "96GB DDR5-5600 RDIMM", 22.0, "DDR5_RDIMM", 96),
    ]
    # ---------------- Storage ----------------
    st = lambda b, m, pr, typ, itf, form, gb, plp, wl, grade="enterprise", tdp=8: _p(
        "storage", b, m, pr, "baru", grade, storage_type=typ, interface=itf, drive_form=form,
        capacity_gb=gb, plp=plp, workload_rating=wl, tdp_w=tdp)
    P += [
        st("Kingston", "NV3 1TB M.2", 1.4, "SSD", "NVMe", "M.2", 1000, False, "consumer", "consumer", 6),
        st("Samsung", "PM893 480GB", 1.7, "SSD", "SATA", "2.5", 480, True, "enterprise", tdp=3),
        st("Samsung", "PM893 960GB", 3.0, "SSD", "SATA", "2.5", 960, True, "enterprise", tdp=3),
        st("Kingston", "DC600M 1.92TB", 5.7, "SSD", "SATA", "2.5", 1920, True, "enterprise", tdp=3),
        st("Samsung", "PM893 3.84TB", 10.8, "SSD", "SATA", "2.5", 3840, True, "enterprise", tdp=3),
        st("Micron", "7450 PRO 960GB M.2", 3.4, "SSD", "NVMe", "M.2", 960, True, "enterprise"),
        st("Micron", "7450 PRO 1.92TB M.2", 6.3, "SSD", "NVMe", "M.2", 1920, True, "enterprise"),
        st("Samsung", "PM9A3 1.92TB U.2", 6.7, "SSD", "NVMe", "U.2", 1920, True, "enterprise", tdp=12),
        st("Samsung", "PM9A3 3.84TB U.2", 12.3, "SSD", "NVMe", "U.2", 3840, True, "enterprise", tdp=12),
        st("Samsung", "PM9A3 7.68TB U.2", 23.5, "SSD", "NVMe", "U.2", 7680, True, "enterprise", tdp=12),
        st("WD", "Red Plus 4TB", 1.9, "HDD", "SATA", "3.5", 4000, False, "nas", "prosumer", 5),
        st("WD", "Red Pro 8TB", 4.3, "HDD", "SATA", "3.5", 8000, False, "nas", "prosumer", 7),
        st("Seagate", "IronWolf Pro 12TB", 6.2, "HDD", "SATA", "3.5", 12000, False, "nas", "prosumer", 7),
        st("Seagate", "Exos X16 16TB", 7.4, "HDD", "SATA", "3.5", 16000, False, "enterprise", tdp=9),
        st("Toshiba", "MG09 18TB", 8.1, "HDD", "SATA", "3.5", 18000, False, "enterprise", tdp=9),
        st("Seagate", "Exos X20 20TB", 9.3, "HDD", "SATA", "3.5", 20000, False, "enterprise", tdp=9),
        st("Seagate", "Exos X16 12TB SAS", 6.6, "HDD", "SAS", "3.5", 12000, False, "enterprise", tdp=9),
        st("WD", "Purple 4TB", 1.8, "HDD", "SATA", "3.5", 4000, False, "surveillance", "prosumer", 5),
        st("WD", "Purple Pro 8TB", 3.9, "HDD", "SATA", "3.5", 8000, False, "surveillance", "prosumer", 7),
        st("WD", "Purple Pro 14TB", 6.4, "HDD", "SATA", "3.5", 14000, False, "surveillance", "prosumer", 7),
    ]
    # ---------------- PSU ----------------
    psu = lambda b, m, pr, w, eff, grade="prosumer": _p("psu", b, m, pr, "baru", grade, wattage=w, efficiency=eff, form_factor="ATX")
    P += [
        psu("FSP", "HV Pro 550W", 0.8, 550, "80+ Bronze", "consumer"),
        psu("Seasonic", "Focus GX-650", 1.6, 650, "80+ Gold"),
        psu("Seasonic", "Focus GX-850", 2.2, 850, "80+ Gold"),
        psu("Corsair", "RM1000e", 2.9, 1000, "80+ Gold"),
        psu("Seasonic", "Prime TX-1300", 5.2, 1300, "80+ Titanium"),
        psu("Seasonic", "Prime TX-1600", 6.4, 1600, "80+ Titanium"),
    ]
    # ---------------- Chassis ----------------
    ch = lambda b, m, pr, typ, ru, ffs, b35, b25, psu_w, red, cool_h, gpu_sup, gpu_len, gpus, grade="enterprise": _p(
        "chassis", b, m, pr, "baru", grade, chassis_type=typ, rack_units=ru, form_factor=ffs,
        bays_35=b35, bays_25=b25, psu_included_w=psu_w, psu_redundant=red,
        max_cooler_height_mm=cool_h, gpu_support=gpu_sup, max_gpu_length_mm=gpu_len, max_gpus=gpus)
    P += [
        ch("Cooler Master", "Elite 301", 0.6, "tower", 0, "mATX", 2, 2, 0, False, 160, "full_height", 300, 1, "consumer"),
        ch("Phanteks", "Enthoo Pro 2", 2.6, "tower", 0, "EATX|ATX|mATX", 12, 4, 0, False, 195, "full_height", 503, 2, "prosumer"),
        ch("Fractal Design", "Define 7 XL", 3.7, "tower", 0, "EATX|ATX|mATX", 18, 5, 0, False, 185, "full_height", 524, 2, "prosumer"),
        ch("Jonsbo", "N5", 3.5, "tower", 0, "ATX|mATX", 12, 4, 0, False, 130, "full_height", 335, 1, "prosumer"),
        ch("SilverStone", "CS382", 3.1, "tower", 0, "mATX", 8, 1, 0, False, 146, "full_height", 280, 1, "prosumer"),
        ch("Supermicro", "CSE-813MF2TQC-505CB (1U)", 6.6, "rack", 1, "ATX|mATX", 4, 0, 500, False, 27, "none", 0, 0),
        ch("Supermicro", "CSE-825TQC-R802LPB (2U)", 10.5, "rack", 2, "EATX|ATX|mATX", 8, 0, 800, True, 64, "low_profile", 168, 2),
        ch("Supermicro", "CSE-826BE1C-R920LPB (2U)", 12.5, "rack", 2, "EATX|ATX|mATX", 12, 0, 920, True, 64, "low_profile", 168, 2),
        ch("Supermicro", "CSE-846BE1C-R1K23B (4U)", 19.0, "rack", 4, "EATX|ATX|mATX", 24, 0, 1200, True, 120, "full_height", 280, 2),
        ch("Rosewill", "RSV-L4500U (4U)", 2.4, "rack", 4, "ATX|mATX", 15, 0, 0, False, 160, "full_height", 330, 2, "prosumer"),
        ch("Rosewill", "RSV-L4412U (4U)", 4.3, "rack", 4, "EATX|ATX|mATX", 12, 0, 0, False, 160, "full_height", 330, 2, "prosumer"),
        ch("Generic OEM", "4U GPU Server Chassis 4-GPU, PSU redundan 2000W", 23.0, "rack", 4, "EATX|ATX", 8, 4, 2000, True, 160, "full_height", 320, 4),
    ]
    # ---------------- Cooler ----------------
    co = lambda b, m, pr, socks, h, grade="prosumer": _p("cooler", b, m, pr, "baru", grade, socket=socks, cooler_height_mm=h)
    P += [
        co("Deepcool", "AK400", 0.45, "LGA1700|AM5|LGA2011-3", 155, "consumer"),
        co("Thermalright", "Peerless Assassin 120 SE", 0.6, "LGA1700|AM5|LGA2011-3", 157, "consumer"),
        co("Noctua", "NH-U12S DX-4677", 2.3, "LGA4677", 158),
        co("Noctua", "NH-U14S TR5-SP6", 2.5, "SP5", 165),
        co("Dynatron", "Q5 1U (LGA1700)", 1.2, "LGA1700", 27, "enterprise"),
        co("Dynatron", "A47 1U (AM5)", 1.3, "AM5", 27, "enterprise"),
        co("Dynatron", "R12 1U (LGA2011-3)", 0.9, "LGA2011-3", 27, "enterprise"),
        co("Supermicro", "SNK-P0068PS 2U (LGA4677)", 1.5, "LGA4677", 64, "enterprise"),
        co("Dynatron", "J2 2U (SP5)", 1.6, "SP5", 64, "enterprise"),
        co("Dynatron", "L18 2U aktif (LGA1700/AM5)", 1.1, "LGA1700|AM5", 64, "enterprise"),
    ]
    # ---------------- NIC ----------------
    nic = lambda b, m, pr, sp, ports, ptype, cond="baru": _p("nic", b, m, pr, cond, nic_speed_gbps=sp, nic_ports=ports, nic_port_type=ptype, low_profile=True, tdp_w=10)
    P += [
        nic("Intel", "I350-T4 (4x1GbE)", 0.8, 1, 4, "RJ45", "bekas"),
        nic("Intel", "X550-T2 (2x10GbE)", 3.7, 10, 2, "RJ45"),
        nic("Intel", "X710-DA2 (2x10G SFP+)", 3.3, 10, 2, "SFP+"),
        nic("NVIDIA Mellanox", "ConnectX-4 Lx (2x25G)", 1.7, 25, 2, "SFP28", "bekas"),
        nic("Broadcom", "P225P (2x25G SFP28)", 5.6, 25, 2, "SFP28"),
        nic("NVIDIA Mellanox", "ConnectX-6 Dx (2x100G)", 14.5, 100, 2, "QSFP56"),
    ]
    # ---------------- HBA / RAID ----------------
    hba = lambda b, m, pr, ports, raid, cond="baru": _p("hba_raid", b, m, pr, cond, hba_ports=ports, raid_hw=raid, low_profile=True, tdp_w=15)
    P += [
        hba("Broadcom/LSI", "9300-8i (IT mode)", 0.9, 8, False, "bekas"),
        hba("Broadcom/LSI", "9300-16i (IT mode)", 1.9, 16, False, "bekas"),
        hba("Broadcom", "HBA 9500-8i", 6.6, 8, False),
        hba("Broadcom", "MegaRAID 9560-8i", 11.2, 8, True),
    ]
    # ---------------- GPU ----------------
    gpu = lambda b, m, pr, vram, length, width, cool, lp, tdp, grade="enterprise", cond="baru": _p(
        "gpu", b, m, pr, cond, grade, vram_gb=vram, gpu_length_mm=length, gpu_slot_width=width,
        gpu_cooling=cool, low_profile=lp, tdp_w=tdp)
    P += [
        gpu("NVIDIA", "Tesla T4 16GB", 11.5, 16, 168, 1, "passive", True, 70, cond="bekas"),
        gpu("NVIDIA", "RTX 4000 SFF Ada 20GB", 22.5, 20, 168, 2, "active", True, 70),
        gpu("NVIDIA", "L4 24GB", 46.0, 24, 168, 1, "passive", True, 72),
        gpu("NVIDIA", "RTX 5060 Ti 16GB", 8.7, 16, 250, 2, "active", False, 180, "consumer"),
        gpu("NVIDIA", "RTX A4000 16GB", 17.5, 16, 241, 1, "active", False, 140, "prosumer"),
        gpu("NVIDIA", "RTX 5090 32GB", 56.0, 32, 304, 2, "active", False, 575, "consumer"),
        gpu("NVIDIA", "L40S 48GB", 142.0, 48, 267, 2, "passive", False, 350),
        gpu("NVIDIA", "RTX PRO 6000 Blackwell 96GB", 148.0, 96, 267, 2, "active", False, 600, "prosumer"),
    ]
    # ---------------- UPS ----------------
    ups = lambda b, m, pr, va, w, rack, grade="prosumer": _p("ups", b, m, pr, "baru", grade, ups_va=va, ups_watt=w, rack_mountable=rack)
    P += [
        ups("APC", "Back-UPS BX1200MI-MS", 2.3, 1200, 650, False, "consumer"),
        ups("APC", "Smart-UPS SMT1500IC", 9.8, 1500, 1000, False),
        ups("APC", "Smart-UPS SMT1500RMI2UC", 13.5, 1500, 1000, True, "enterprise"),
        ups("APC", "Smart-UPS SMT3000IC", 18.5, 3000, 2700, False),
        ups("APC", "Smart-UPS SRT3000RMXLI", 32.0, 3000, 2700, True, "enterprise"),
    ]
    # ---------------- Rack cabinet ----------------
    rk = lambda b, m, pr, ru: _p("rack_cabinet", b, m, pr, "baru", "prosumer", rack_units=ru)
    P += [
        rk("Indorack", "Wallmount 9U (dalam 500mm)", 1.7, 9),
        rk("Indorack", "Standing 20U (dalam 900mm)", 4.8, 20),
        rk("Indorack", "Standing 42U (dalam 1000mm)", 9.5, 42),
    ]

    df = pd.DataFrame(P)
    prefix = {"cpu": "CPU", "motherboard": "MB", "ram": "RAM", "storage": "STO", "psu": "PSU",
              "chassis": "CHS", "cooler": "COL", "nic": "NIC", "hba_raid": "HBA", "gpu": "GPU",
              "ups": "UPS", "rack_cabinet": "RCK"}
    df.insert(0, "part_id", [f"{prefix[c]}-{i:03d}" for c, i in
                             zip(df["category"], df.groupby("category").cumcount() + 1)])
    df["price_source"] = PRICE_SOURCE
    df["price_checked"] = PRICE_CHECKED
    return df


COLUMN_ORDER = [
    "part_id", "category", "brand", "model", "condition", "grade", "price_idr",
    "socket", "memory_type", "cores", "threads", "base_ghz", "boost_ghz", "tdp_w",
    "memory_slots", "max_memory_gb", "module_gb", "form_factor", "cpu_count_supported",
    "sata_ports", "m2_slots", "u2_ports", "pcie_slots", "onboard_nic_gbps", "ipmi",
    "storage_type", "interface", "drive_form", "capacity_gb", "plp", "workload_rating",
    "wattage", "efficiency",
    "chassis_type", "rack_units", "bays_35", "bays_25", "psu_included_w", "psu_redundant",
    "max_cooler_height_mm", "gpu_support", "max_gpu_length_mm", "max_gpus", "cooler_height_mm",
    "nic_speed_gbps", "nic_ports", "nic_port_type", "low_profile", "hba_ports", "raid_hw",
    "vram_gb", "gpu_length_mm", "gpu_slot_width", "gpu_cooling",
    "ups_va", "ups_watt", "rack_mountable", "price_source", "price_checked",
]


def catalog():
    return build_parts()[COLUMN_ORDER]


if __name__ == "__main__":
    c = catalog()
    print(c.shape)
    print(c.category.value_counts())

"""Recommender berbasis aturan (rule-based) yang membuat LABEL rekomendasi.

Alur: kebutuhan client (terstruktur) -> spesifikasi target (sizing) ->
pencarian kombinasi part termurah yang lolos semua aturan wajib di compatibility.py.

Ini adalah "baseline pakar" untuk melabeli data sintetis, BUKAN model AI final.
Asumsi sizing dijelaskan di docs/asumsi_sizing.md.
"""
import math
import pandas as pd
from compatibility import check_config, config_price, estimate_load_w, PSU_HEADROOM, UPS_HEADROOM

TIER_FACTOR = {"hemat": 1.0, "seimbang": 1.4}
GB_PER_CAM_DAY = 43.2      # kamera 1080p H.265 ~4 Mbps rekam terus-menerus
RAM_COUNTS = [1, 2, 4, 6, 8, 12, 16]


# ------------------------------------------------------------------ sizing
def size_requirements(req, tier):
    f = TIER_FACTOR[tier]
    uc = req["use_case"]
    u = req.get("num_users") or 0
    spec = dict(min_cores=4, min_ram_gb=16, data_tb=float(req.get("storage_tb") or 0),
                data_media="HDD", hdd_class="nas", gpu_vram_gb=0, nic_gbps=1,
                os_mirror=req.get("uptime") == "24x7", min_boost_ghz=0)
    if uc == "file_server":
        spec.update(min_cores=4, min_ram_gb=16 if u <= 25 else 32 if u <= 100 else 64,
                    nic_gbps=10 if u > 50 else 1)
        if spec["data_tb"] <= 2:
            spec["data_media"] = "SSD"
    elif uc == "backup_server":
        spec.update(min_cores=4, min_ram_gb=max(16, spec["data_tb"]), nic_gbps=10 if spec["data_tb"] > 40 else 1)
    elif uc == "web_hosting":
        v = req.get("visitors_per_day") or 1000
        spec.update(min_cores=4 + 2 * math.ceil(v / 10000), min_ram_gb=16 + 8 * math.ceil(v / 20000),
                    data_media="NVMe", nic_gbps=1)
    elif uc == "database_erp":
        spec.update(min_cores=max(4, math.ceil(u / 8)), min_ram_gb=max(16, u), data_media="NVMe",
                    nic_gbps=10 if u > 100 else 1, os_mirror=True)
    elif uc == "virtualization":
        vm = req.get("vm_count") or 4
        spec.update(min_cores=max(8, vm), min_ram_gb=16 + 8 * vm, data_media="NVMe",
                    nic_gbps=10 if vm > 10 else 1)
        spec["data_tb"] = max(spec["data_tb"], round(0.15 * vm, 2))
    elif uc == "ai_ml":
        p = req.get("model_params_b") or 8
        vram = p * 0.7 + 4 if req.get("ai_task") == "inferensi" else p * 1.5 + 6
        spec.update(min_cores=8 if p <= 14 else 16, gpu_vram_gb=math.ceil(vram), data_media="NVMe",
                    nic_gbps=10 if p >= 32 else 1)
        spec["min_ram_gb"] = max(32, 2 * spec["gpu_vram_gb"])
        spec["data_tb"] = max(spec["data_tb"], 2.0)
    elif uc == "cctv_nvr":
        cams, days = req.get("cameras") or 8, req.get("retention_days") or 14
        spec.update(min_cores=4 + 2 * (cams // 32), min_ram_gb=16 if cams <= 32 else 32,
                    hdd_class="surveillance", nic_gbps=10 if cams > 64 else 1)
        spec["data_tb"] = round(cams * days * GB_PER_CAM_DAY / 1000, 1)
    elif uc == "game_server":
        pl = req.get("players") or 20
        spec.update(min_cores=4 + pl // 20, min_ram_gb=max(16, 8 + pl // 4), data_media="NVMe",
                    min_boost_ghz=5.0)
        spec["data_tb"] = max(spec["data_tb"], 0.5)
    elif uc == "ad_email":
        spec.update(min_cores=4, min_ram_gb=16 + 4 * math.ceil(u / 25), data_media="SSD", os_mirror=True)
        spec["data_tb"] = max(spec["data_tb"], round(u * 0.01, 2))
    elif uc == "dev_ci":
        d = req.get("devs") or 5
        spec.update(min_cores=max(8, d), min_ram_gb=32 + 2 * d, data_media="NVMe",
                    nic_gbps=10 if d > 20 else 1)
        spec["data_tb"] = max(spec["data_tb"], 1.0)
    # headroom tier
    spec["min_cores"] = math.ceil(spec["min_cores"] * f)
    spec["min_ram_gb"] = math.ceil(spec["min_ram_gb"] * f)
    spec["data_tb"] = round(spec["data_tb"] * (1.0 if tier == "hemat" else 1.3), 2)
    if tier == "hemat" and req.get("uptime") != "24x7" and uc not in ("database_erp", "ad_email"):
        spec["os_mirror"] = False
    spec["redundant_psu"] = req.get("uptime") == "24x7"
    spec["tier"] = tier
    return spec


# ------------------------------------------------------------------ helpers
def _allowed(df, req):
    if not req.get("allow_used"):
        df = df[df.condition != "bekas"]
    return df


def ram_options(mb, ram_df, ncpu, min_gb):
    frac = ncpu / mb.cpu_count_supported
    slots, maxgb = int(mb.memory_slots * frac), mb.max_memory_gb * frac
    out = []
    for _, r in ram_df[ram_df.memory_type == mb.memory_type].iterrows():
        for n in RAM_COUNTS:
            if n > slots or n * r.module_gb > maxgb or n * r.module_gb < min_gb:
                continue
            if slots >= 2 and n == 1:
                continue
            if ncpu == 2 and n % 2:
                continue
            out.append((r.part_id, n, n * r.price_idr))
            break
    return sorted(out, key=lambda x: x[2])


def platform_options(cat_df, req, spec, k=8):
    cpus = _allowed(cat_df[cat_df.category == "cpu"], req)
    mbs = _allowed(cat_df[cat_df.category == "motherboard"], req)
    rams = _allowed(cat_df[cat_df.category == "ram"], req)
    out = []
    for _, c in cpus.iterrows():
        if c.boost_ghz < spec["min_boost_ghz"]:
            continue
        for _, m in mbs[mbs.socket == c.socket].iterrows():
            for n in range(1, int(m.cpu_count_supported) + 1):
                if c.cores * n < spec["min_cores"]:
                    continue
                ro = ram_options(m, rams, n, spec["min_ram_gb"])
                if not ro:
                    continue
                rid, rn, rcost = ro[0]
                cost = c.price_idr * n + m.price_idr + rcost
                out.append(dict(cpu=c.part_id, ncpu=n, mb=m.part_id, ram=rid, nram=rn, cost=cost))
    out.sort(key=lambda d: d["cost"])
    return out[:k]


def _raid_layout(n_data, media):
    if media == "HDD":
        if n_data == 1: return "RAID1", 2
        if n_data <= 3: return "RAID5", n_data + 1
        return "RAID6", n_data + 2
    if n_data == 1: return "RAID1", 2
    return "RAID10", 2 * n_data


def storage_plans(cat_df, req, spec, mb, k=6):
    """List of (items, desc, cost). items = [(pid, qty)]."""
    price = dict(zip(cat_df.part_id, cat_df.price_idr))
    sto = _allowed(cat_df[cat_df.category == "storage"], req)
    sto = sto[sto.interface != "SAS"]
    m2_free = int(mb.m2_slots)
    plans = []
    # OS drive(s)
    if spec["os_mirror"]:
        os_items = [("STO-002", 2)]          # 2x PM893 480GB RAID1
        os_desc = "OS: 2x SSD SATA enterprise RAID1"
    elif m2_free >= 1 and spec["data_media"] != "NVMe":
        pid = "STO-001" if (spec["tier"] == "hemat" and req.get("uptime") != "24x7") else "STO-006"
        os_items = [(pid, 1)]; m2_free -= 1
        os_desc = "OS: 1x SSD NVMe M.2"
    else:
        os_items = [("STO-002", 1)]
        os_desc = "OS: 1x SSD SATA"
    tb = spec["data_tb"]
    if tb <= 0.4 and spec["data_media"] != "HDD":
        return [(os_items, os_desc + " (data di drive OS)", sum(price[p] * q for p, q in os_items))]
    media = spec["data_media"]
    if media == "HDD":
        cand = sto[(sto.storage_type == "HDD") & (sto.workload_rating.isin(
            ["surveillance"] if spec["hdd_class"] == "surveillance" else ["nas", "enterprise"]))]
    elif media == "SSD":
        cand = sto[(sto.storage_type == "SSD") & (sto.interface == "SATA")]
    else:  # NVMe; jika slot M.2/U.2 tidak cukup, jatuh ke SSD SATA enterprise
        cand = sto[(sto.storage_type == "SSD") & (sto.plp == True)]
    for _, d in cand.iterrows():
        n_data = max(1, math.ceil(tb * 1000 / d.capacity_gb))
        level, n = _raid_layout(n_data, "HDD" if media == "HDD" else "SSD")
        if d.drive_form == "M.2" and n > m2_free: continue
        if d.drive_form == "U.2" and n > mb.u2_ports: continue
        if n > 24: continue
        items = os_items + [(d.part_id, n)]
        cost = sum(price[p] * q for p, q in items)
        if media == "NVMe" and d.interface != "NVMe":
            cost_rank = cost * 1.25   # utamakan NVMe bila memungkinkan
        else:
            cost_rank = cost
        plans.append((items, f"{os_desc}; Data: {n}x {d.model} {level} (~{n_data*d.capacity_gb/1000:.1f}TB efektif)", cost, cost_rank))
    if media == "NVMe" and any("NVMe" in str(cat_df.loc[cat_df.part_id == p[0][-1][0], "interface"].iloc[0]) for p in plans):
        plans = [p for p in plans if cat_df.loc[cat_df.part_id == p[0][-1][0], "interface"].iloc[0] == "NVMe"]
    plans.sort(key=lambda x: x[3])
    return [p[:3] for p in plans[:k]]


def gpu_options(cat_df, req, spec, k=6):
    if spec["gpu_vram_gb"] <= 0:
        return [[]]
    g = _allowed(cat_df[cat_df.category == "gpu"], req)
    out = []
    for _, r in g.iterrows():
        n = math.ceil(spec["gpu_vram_gb"] / r.vram_gb)
        if n <= 4:
            out.append(([(r.part_id, n)], n * r.price_idr))
    out.sort(key=lambda x: x[1])
    return [o[0] for o in out[:k]]


def pick_cheapest(df, cond):
    d = df[cond]
    return None if d.empty else d.sort_values("price_idr").iloc[0]


def build(req, tier, cat_df, force_form=None):
    cat = cat_df.set_index("part_id", drop=False)
    spec = size_requirements(req, tier)
    form = force_form or req.get("form_pref")
    if form is None:
        form = "rack" if (req.get("has_rack") or spec["redundant_psu"]) else "tower"
    chs = cat_df[(cat_df.category == "chassis") & (cat_df.chassis_type == form)]
    if spec["redundant_psu"] and form == "rack":
        chs = chs[chs.psu_redundant == True]
    if req.get("noise_sensitive"):
        chs = chs[chs.chassis_type == "tower"] if form == "tower" else chs
    best = None
    for plat in platform_options(cat_df, req, spec):
        mb = cat.loc[plat["mb"]]
        cpu = cat.loc[plat["cpu"]]
        base = [(plat["cpu"], plat["ncpu"]), (plat["mb"], 1), (plat["ram"], plat["nram"])]
        if best and plat["cost"] >= best["total_price_idr"]:
            break
        for s_items, s_desc, s_cost in storage_plans(cat_df, req, spec, mb):
            for g_items in gpu_options(cat_df, req, spec):
                g_cost = sum(cat.loc[p].price_idr * q for p, q in g_items)
                if best and plat["cost"] + s_cost + g_cost >= best["total_price_idr"]:
                    continue
                for _, ch in chs.sort_values("price_idr").iterrows():
                    cfg = base + s_items + g_items + [(ch.part_id, 1)]
                    co = pick_cheapest(cat_df, (cat_df.category == "cooler") &
                                       cat_df.socket.fillna("").str.contains(cpu.socket, regex=False) &
                                       (cat_df.cooler_height_mm <= ch.max_cooler_height_mm))
                    if co is None:
                        continue
                    cfg.append((co.part_id, plat["ncpu"]))
                    # controller tambahan
                    nsata = sum(q for p, q in cfg if cat.loc[p].category == "storage" and cat.loc[p].interface == "SATA")
                    over = max(0, nsata - mb.sata_ports)
                    if over:
                        hbas = _allowed(cat_df[cat_df.category == "hba_raid"], req)
                        hbas = hbas[hbas.raid_hw == False].sort_values("price_idr")
                        h = next((r for _, r in hbas.iterrows() if r.hba_ports >= over), None)
                        if h is None:
                            h = hbas.iloc[0]
                        cfg.append((h.part_id, math.ceil(over / h.hba_ports)))
                    if spec["nic_gbps"] > mb.onboard_nic_gbps:
                        nics = _allowed(cat_df[(cat_df.category == "nic") & (cat_df.nic_speed_gbps >= spec["nic_gbps"])], req)
                        if spec["nic_gbps"] == 10:
                            nics = nics[nics.nic_port_type == "RJ45"] if (nics.nic_port_type == "RJ45").any() else nics
                        cfg.append((nics.sort_values("price_idr").iloc[0].part_id, 1))
                    load = estimate_load_w(cfg, cat)
                    if ch.psu_included_w == 0:
                        ps = pick_cheapest(cat_df, (cat_df.category == "psu") & (cat_df.wattage >= PSU_HEADROOM * load))
                        if ps is None:
                            continue
                        cfg.append((ps.part_id, 1))
                    ups_df = cat_df[(cat_df.category == "ups") & (cat_df.ups_watt >= UPS_HEADROOM * load)]
                    if form == "rack" and req.get("has_rack"):
                        ups_df = ups_df[ups_df.rack_mountable == True] if (ups_df.rack_mountable == True).any() else ups_df
                    if tier == "seimbang" or req.get("uptime") == "24x7":
                        ups_df = ups_df[ups_df.grade != "consumer"] if (ups_df.grade != "consumer").any() else ups_df
                    if not ups_df.empty:
                        cfg.append((ups_df.sort_values("price_idr").iloc[0].part_id, 1))
                    if form == "rack" and req.get("has_rack") is not True:
                        cfg.append(("RCK-002", 1))
                    errs, warns = check_config(cfg, cat, req.get("uptime"), req.get("allow_used"))
                    if errs:
                        continue
                    price = config_price(cfg, cat)
                    if best is None or price < best["total_price_idr"]:
                        best = dict(config=cfg, total_price_idr=price, storage_desc=s_desc, spec=spec,
                                    load_w=load, warnings=warns, form=form)
                    break  # chassis termurah yang lolos sudah ditemukan
    return best


def build_tier(req, tier, cat_df):
    res = build(req, tier, cat_df)
    # tower tidak cukup (GPU besar / banyak drive) dan client tidak memaksa tower -> coba rackmount
    if res is None and req.get("form_pref") is None and not req.get("noise_sensitive"):
        res = build(req, tier, cat_df, force_form="rack")
    return res


def build_both(req, cat_df):
    return build_tier(req, "hemat", cat_df), build_tier(req, "seimbang", cat_df)


def choose(req, hem, seim):
    """Pilih tier sesuai budget dari dua hasil build."""
    budget = req.get("budget_idr")
    if seim is None and hem is None:
        return dict(status="tidak_ditemukan", tier=None)
    if budget is None or (isinstance(budget, float) and math.isnan(budget)):
        res, tier, status = seim or hem, "seimbang" if seim else "hemat", "budget_tidak_disebut"
    elif seim and seim["total_price_idr"] <= budget:
        res, tier, status = seim, "seimbang", "sesuai_budget"
    elif hem and hem["total_price_idr"] <= budget:
        res, tier, status = hem, "hemat", "sesuai_budget"
    else:
        res, tier, status = hem or seim, "hemat" if hem else "seimbang", "budget_kurang"
    res = dict(res)
    res.update(tier=tier, status=status)
    return res


def recommend(req, cat_df):
    hem, seim = build_both(req, cat_df)
    return choose(req, hem, seim)

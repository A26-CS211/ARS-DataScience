"""Membangun seluruh dataset paket Rekomendasi Part Server ARS.

Jalankan:  python scripts/generate_dataset.py   (dari folder ARS-ServerRecommendation)
Hasil deterministik (seed tetap). Data client SINTETIS: teks kebutuhan dibuat dari
template + variasi gaya bahasa, label rekomendasi dibuat oleh recommender.py.
"""
import json, math, os, random, re, sys
from multiprocessing import Pool
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import catalog as catalog_mod
import compatibility
import recommender

ROOT = os.path.dirname(HERE)
RAW, PROC = os.path.join(ROOT, "data", "raw"), os.path.join(ROOT, "data", "processed")
SEED = 2026
N_REQUESTS = 1200

USE_CASES = {
    # use_case: (bobot, sektor yang cocok)
    "file_server": (0.15, ["kantor notaris", "kantor konsultan pajak", "studio desain", "sekolah", "perusahaan kontraktor", "kantor akuntan", "UMKM percetakan"]),
    "backup_server": (0.07, ["perusahaan logistik", "kantor akuntan", "rumah sakit", "software house", "kampus"]),
    "web_hosting": (0.09, ["toko online", "media berita lokal", "sekolah", "agensi digital", "travel umroh"]),
    "database_erp": (0.12, ["pabrik garmen", "distributor sembako", "klinik", "rumah sakit", "koperasi simpan pinjam", "minimarket berjaringan", "hotel"]),
    "virtualization": (0.12, ["software house", "kampus", "perusahaan logistik", "kantor pemerintah daerah", "ISP lokal", "bank perkreditan rakyat"]),
    "ai_ml": (0.10, ["startup AI", "kampus", "lab riset", "software house", "perusahaan fintech", "studio animasi"]),
    "cctv_nvr": (0.12, ["pabrik", "gudang", "perumahan cluster", "sekolah", "mall kecil", "SPBU", "hotel"]),
    "game_server": (0.05, ["komunitas game", "warnet esports", "kreator konten", "sekolah (ekskul)"]),
    "ad_email": (0.08, ["kantor pemerintah daerah", "perusahaan asuransi", "sekolah", "pabrik", "kantor hukum"]),
    "dev_ci": (0.06, ["software house", "startup", "tim IT internal bank", "agensi digital"]),
    "di_luar_cakupan": (0.02, ["perorangan"]),
    "perlu_klarifikasi": (0.02, ["perorangan", "UMKM"]),
}
UC_LABEL_ID = {
    "file_server": "file server", "backup_server": "server backup", "web_hosting": "web server",
    "database_erp": "server database/ERP", "virtualization": "server virtualisasi",
    "ai_ml": "server AI/GPU", "cctv_nvr": "server CCTV (NVR)", "game_server": "game server",
    "ad_email": "server domain & email", "dev_ci": "server development/CI",
}


# ------------------------------------------------------------ teks
def fmt_juta(x):
    j = x / 1e6
    return f"{j:.0f}" if abs(j - round(j)) < 1e-9 else f"{j:.1f}".replace(".", ",")


def budget_phrase(rng, b, is_range):
    j = fmt_juta(b)
    if is_range:
        lo = fmt_juta(round(b * rng.choice([0.7, 0.75, 0.8]) / 1e6) * 1e6)
        return rng.choice([f"budget sekitar {lo}-{j} juta", f"dana kami kisaran Rp{lo} jt s/d Rp{j} jt",
                           f"anggaran antara {lo} sampai {j} juta"])
    rp = f"Rp {int(b):,}".replace(",", ".")
    return rng.choice([f"budget maksimal {j} juta", f"anggaran kami {rp}", f"dana yang ada {j}jt",
                       f"budgetnya {j} juta", f"maks {j} jt ya", f"kami siapkan dana {rp}",
                       f"plafon anggaran {j} juta rupiah"])


def opener(rng, sector, style):
    if style == "formal":
        return rng.choice([f"Selamat siang, kami dari {sector}.", f"Dengan hormat, kami {sector} ingin berkonsultasi.",
                           f"Halo ARS, saya mewakili {sector}.", f"Permisi, kami {sector} sedang merencanakan pengadaan server."])
    if style == "santai":
        return rng.choice([f"Halo kak, aku dari {sector}.", f"Pagi min, mau tanya nih buat {sector}.",
                           f"Gan, saya punya {sector}.", f"Halo, mau konsul dong, usaha saya {sector}."])
    return rng.choice([f"{sector}.", f"buat {sector}.", ""])


def body(rng, uc, r):
    u = r.get("num_users")
    if uc == "file_server":
        return rng.choice([
            f"Kami butuh server untuk menyimpan dan berbagi file kantor untuk {u} karyawan, perkiraan data {r['storage_tb']:g} TB.",
            f"Mau bikin NAS / file sharing buat {u} orang, datanya kira-kira {r['storage_tb']:g} TB dokumen dan gambar.",
            f"Perlu tempat simpan file terpusat, user {u}, kapasitas sekitar {r['storage_tb']:g}TB.",
        ])
    if uc == "backup_server":
        return rng.choice([
            f"Kami ingin server khusus backup harian dari semua PC dan server lain, total data sekitar {r['storage_tb']:g} TB.",
            f"Butuh server backup, kapasitas yang harus ditampung kira-kira {r['storage_tb']:g} TB.",
        ])
    if uc == "web_hosting":
        return rng.choice([
            f"Kami mau hosting website dan aplikasi sendiri, pengunjung sekitar {r['visitors_per_day']:,} per hari.".replace(",", "."),
            f"Butuh server untuk web toko online, traffic kira-kira {r['visitors_per_day']:,} visitor/hari.".replace(",", "."),
            f"Mau pindah dari shared hosting ke server sendiri, pengunjung web {r['visitors_per_day']:,} sehari.".replace(",", "."),
        ])
    if uc == "database_erp":
        return rng.choice([
            f"Kami butuh server untuk aplikasi ERP/akuntansi dan database, dipakai {u} user bersamaan.",
            f"Server buat database sistem kasir dan stok, yang akses sekitar {u} orang.",
            f"Rencana pasang SIMRS / sistem informasi internal dengan {u} pengguna aktif.",
        ])
    if uc == "virtualization":
        return rng.choice([
            f"Kami mau satu server Proxmox untuk menjalankan sekitar {r['vm_count']} VM.",
            f"Butuh server virtualisasi (VMware/Proxmox) buat {r['vm_count']} virtual machine berbagai aplikasi.",
            f"Rencananya konsolidasi {r['vm_count']} server lama jadi VM di satu mesin.",
        ])
    if uc == "ai_ml":
        task = "inferensi/chatbot" if r["ai_task"] == "inferensi" else "fine-tuning"
        return rng.choice([
            f"Kami ingin menjalankan LLM lokal ukuran sekitar {r['model_params_b']}B parameter untuk {task}.",
            f"Butuh server GPU buat {task} model AI kira-kira {r['model_params_b']} miliar parameter.",
            f"Mau bikin server AI on-premise, modelnya kelas {r['model_params_b']}B, kebutuhannya {task}.",
        ])
    if uc == "cctv_nvr":
        return rng.choice([
            f"Kami punya {r['cameras']} kamera CCTV 1080p dan ingin rekaman tersimpan {r['retention_days']} hari.",
            f"Butuh server NVR untuk {r['cameras']} kamera, rekaman disimpan minimal {r['retention_days']} hari.",
            f"CCTV ada {r['cameras']} titik, mau simpan rekaman {r['retention_days']} hari ke belakang.",
        ])
    if uc == "game_server":
        return rng.choice([
            f"Mau bikin server Minecraft/game buat sekitar {r['players']} pemain online bareng.",
            f"Butuh game server dedicated, target {r['players']} player sekaligus.",
        ])
    if uc == "ad_email":
        return rng.choice([
            f"Kami butuh server Active Directory, DNS, dan email internal untuk {u} pegawai.",
            f"Perlu server domain controller + mail server untuk {u} akun.",
        ])
    if uc == "dev_ci":
        return rng.choice([
            f"Server untuk GitLab, CI/CD runner, dan staging buat tim developer {r['devs']} orang.",
            f"Butuh server development (git, docker build, testing) untuk {r['devs']} programmer.",
        ])
    return ""


def extras(rng, r):
    parts = []
    if r["uptime"] == "24x7":
        parts.append(rng.choice(["Server harus nyala 24 jam tanpa henti.", "Sistemnya kritikal, tidak boleh mati.",
                                 "Wajib online 24/7.", "Operasional 24 jam, jadi harus andal."]))
    elif rng.random() < 0.4:
        parts.append(rng.choice(["Dipakai jam kantor saja.", "Tidak harus nyala terus, jam kerja saja."]))
    if r["has_rack"] is True:
        parts.append(rng.choice(["Kami sudah punya rak server.", "Ruang server dan rak sudah ada."]))
    elif r["has_rack"] is False:
        parts.append(rng.choice(["Belum ada rak server.", "Ruangannya kecil, tidak ada rak."]))
    if r["form_pref"] == "tower":
        parts.append(rng.choice(["Maunya model tower saja.", "Lebih suka casing tower biasa."]))
    elif r["form_pref"] == "rack":
        parts.append(rng.choice(["Maunya rackmount.", "Harus bisa dipasang di rak."]))
    if r["noise_sensitive"]:
        parts.append(rng.choice(["Ditaruh di ruang kerja, jadi jangan berisik.", "Mohon yang suaranya halus."]))
    if r["allow_used"] is True:
        parts.append(rng.choice(["Boleh pakai part bekas asal awet.", "Part second tidak masalah supaya hemat."]))
    elif r["allow_used"] is False and rng.random() < 0.5:
        parts.append(rng.choice(["Maunya part baru semua.", "Tidak mau part bekas."]))
    rng.shuffle(parts)
    return parts


def closer(rng, style):
    if style == "formal":
        return rng.choice(["Mohon rekomendasi spesifikasinya.", "Terima kasih atas bantuannya.", "Mohon saran konfigurasi yang sesuai."])
    if style == "santai":
        return rng.choice(["Enaknya rakit apa ya?", "Rekomendasiin dong.", "Thanks kak!", "Kira2 spek apa yg cocok?"])
    return rng.choice(["spek?", "rekomendasi?", ""])


def casualize(t):
    for a, b in [("yang", "yg"), ("untuk", "utk"), ("tidak", "gak"), ("sekitar", "skitar"), ("kira-kira", "kira2"),
                 ("karyawan", "karyawan"), ("dengan", "dgn"), ("juta", "jt")]:
        t = re.sub(rf"\b{a}\b", b, t)
    return t


OUT_OF_SCOPE = [
    "Mau tanya harga cetak 3D braket kipas server 2 buah, bahannya PETG.",
    "Bisa rakitin PC gaming buat main game AAA? budget 20 juta.",
    "Saya mau sewa VPS di luar negeri, ada rekomendasi provider?",
    "Laptop saya mati total, bisa diperbaiki?",
    "Apakah ARS jual server bekas? saya mau beli langsung.",
    "Mau pasang wifi di rumah, router apa yang bagus?",
]
VAGUE = [
    "Mau bikin server, kira-kira berapa ya?",
    "Halo, butuh server untuk kantor. Mohon infonya.",
    "server yg bagus apa ya min",
    "Kami mau upgrade server lama, bisa dibantu?",
    "Butuh rekomendasi server murah.",
    "Perusahaan kami butuh server, budget 50 juta, enaknya spek apa?",
]


def sample_request(rng, i):
    ucs = list(USE_CASES)
    uc = rng.choices(ucs, weights=[USE_CASES[u][0] for u in ucs])[0]
    sector = rng.choice(USE_CASES[uc][1])
    style = rng.choices(["formal", "santai", "singkat"], weights=[0.45, 0.4, 0.15])[0]
    r = dict(request_id=f"REQ-{i:05d}", use_case=uc, sector=sector, style=style, num_users=None,
             visitors_per_day=None, vm_count=None, cameras=None, retention_days=None, model_params_b=None,
             ai_task=None, players=None, devs=None, storage_tb=None, budget_idr=None, budget_is_range=False,
             uptime="standar", form_pref=None, has_rack=None, noise_sensitive=False, allow_used=False)
    if uc in ("di_luar_cakupan", "perlu_klarifikasi"):
        r["text"] = rng.choice(OUT_OF_SCOPE if uc == "di_luar_cakupan" else VAGUE)
        m = re.search(r"budget (\d+) juta", r["text"])
        if m:
            r["budget_idr"] = float(m.group(1)) * 1e6
        return r
    if uc in ("file_server", "database_erp", "ad_email"):
        r["num_users"] = int(rng.choice([5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 75, 100, 150, 200, 300]))
    if uc == "file_server":
        r["storage_tb"] = float(rng.choice([1, 2, 4, 6, 8, 10, 16, 20, 30, 40, 60]))
    if uc == "backup_server":
        r["storage_tb"] = float(rng.choice([4, 8, 12, 20, 30, 50, 80, 100]))
    if uc == "database_erp":
        r["storage_tb"] = float(rng.choice([0.5, 1, 2, 4]))
    if uc == "web_hosting":
        r["visitors_per_day"] = int(rng.choice([500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]))
        r["storage_tb"] = float(rng.choice([0.5, 1, 2]))
    if uc == "virtualization":
        r["vm_count"] = int(rng.choice([3, 4, 5, 6, 8, 10, 12, 15, 20, 30, 40]))
    if uc == "ai_ml":
        r["model_params_b"] = int(rng.choice([7, 8, 14, 32, 70]))
        r["ai_task"] = rng.choices(["inferensi", "fine_tuning"], weights=[0.7, 0.3])[0]
    if uc == "cctv_nvr":
        r["cameras"] = int(rng.choice([8, 16, 24, 32, 48, 64, 100]))
        r["retention_days"] = int(rng.choice([7, 14, 30, 60]))
    if uc == "game_server":
        r["players"] = int(rng.choice([10, 20, 30, 50, 80, 100]))
    if uc == "dev_ci":
        r["devs"] = int(rng.choice([3, 5, 8, 10, 15, 20, 30]))
    p24 = {"database_erp": 0.7, "cctv_nvr": 0.85, "web_hosting": 0.6, "virtualization": 0.6, "ad_email": 0.6,
           "backup_server": 0.3, "file_server": 0.25, "game_server": 0.5, "ai_ml": 0.25, "dev_ci": 0.2}[uc]
    r["uptime"] = "24x7" if rng.random() < p24 else "standar"
    r["has_rack"] = rng.choices([True, False, None], weights=[0.3, 0.25, 0.45])[0]
    fp = rng.random()
    if r["has_rack"] is True:
        r["form_pref"] = "rack" if fp < 0.3 else None
    elif fp < 0.15:
        r["form_pref"] = "tower"
    if r["form_pref"] != "rack" and r["has_rack"] is not True:
        r["noise_sensitive"] = rng.random() < 0.15
    if r["noise_sensitive"] and r["form_pref"] is None:
        r["form_pref"] = "tower"
    r["allow_used"] = rng.choices([True, False], weights=[0.15, 0.85])[0]
    return r


def render_text(rng, r):
    bud = r.get("_budget_text")
    pieces = [opener(rng, r["sector"], r["style"]), body(rng, r["use_case"], r)] + extras(rng, r)
    if bud:
        pieces.append(bud[0].upper() + bud[1:] + ".")
    elif r["budget_idr"] is None and rng.random() < 0.3:
        pieces.append(rng.choice(["Budget belum ditentukan.", "Untuk dana masih fleksibel."]))
    pieces.append(closer(rng, r["style"]))
    t = " ".join(p for p in pieces if p).strip()
    if r["style"] != "formal":
        t = casualize(t)
    if r["style"] == "singkat":
        t = t.lower().replace(". ", ", ")
    return re.sub(r"\s+", " ", t)


def nice_round(x):
    step = 1e6 if x < 30e6 else 5e6 if x < 200e6 else 10e6
    return max(step, round(x / step) * step)


def _work(args):
    r, cat = args
    if r["use_case"] in ("di_luar_cakupan", "perlu_klarifikasi"):
        return r, None, None
    hem, seim = recommender.build_both(r, cat)
    return r, hem, seim


def rp_juta(x):
    s = f"{x/1e6:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"Rp{s} juta"


def explain(r, res, cat):
    if res is None or res.get("status") == "tidak_ditemukan":
        return ""
    ix = cat.set_index("part_id")
    sp = res["spec"]
    need = UC_LABEL_ID[r["use_case"]]
    lines = [f"Kebutuhan terbaca: {need}"]
    for k, lab in [("num_users", "user"), ("vm_count", "VM"), ("cameras", "kamera"), ("players", "pemain"), ("devs", "developer")]:
        if r.get(k):
            lines[-1] += f", {r[k]} {lab}"
    lines[-1] += f"; target minimal {sp['min_cores']} core, RAM {sp['min_ram_gb']} GB"
    if sp["gpu_vram_gb"]:
        lines[-1] += f", VRAM GPU {sp['gpu_vram_gb']} GB"
    if sp["data_tb"]:
        lines[-1] += f", data {sp['data_tb']:g} TB"
    lines[-1] += "."
    cfg = {ix.loc[p].category: (p, q) for p, q in res["config"]}
    cpu = ix.loc[cfg["cpu"][0]]
    ram_p, ram_q = cfg["ram"]
    lines.append(f"Rekomendasi tier {res['tier']}: {cfg['cpu'][1]}x {cpu.brand} {cpu.model} ({int(cpu.cores*cfg['cpu'][1])} core) "
                 f"dengan RAM {int(ix.loc[ram_p].module_gb*ram_q)} GB {ix.loc[ram_p].memory_type.replace('_', ' ')}, "
                 f"chassis {res['form']}.")
    lines.append(res["storage_desc"] + ".")
    if "gpu" in cfg:
        g, q = cfg["gpu"]
        lines.append(f"GPU: {q}x {ix.loc[g].model}.")
    if r["uptime"] == "24x7":
        lines.append("Karena harus 24 jam, dipilih PSU redundan/drive OS mirror dan UPS.")
    tot = res["total_price_idr"]
    b = r.get("budget_idr")
    if res["status"] == "sesuai_budget":
        lines.append(f"Total perkiraan {rp_juta(tot)}, masuk budget {rp_juta(b)}.")
    elif res["status"] == "budget_kurang":
        lines.append(f"Total perkiraan {rp_juta(tot)}, melebihi budget {rp_juta(b)} "
                     f"(kurang {rp_juta(tot-b)}); konfigurasi ini sudah versi paling hemat.")
    else:
        lines.append(f"Total perkiraan {rp_juta(tot)} (budget belum disebutkan).")
    if any(cat.set_index("part_id").loc[p].category == "rack_cabinet" for p, _ in res["config"]):
        lines.append("Termasuk kabinet rak 20U karena client belum menyebut punya rak.")
    lines.append("Hardware dibeli client sendiri; ARS membantu perakitan dan instalasi.")
    return " ".join(lines)


def main():
    rng = random.Random(SEED)
    cat = catalog_mod.catalog()
    reqs = [sample_request(rng, i + 1) for i in range(N_REQUESTS)]
    with Pool(4) as pool:
        results = pool.map(_work, [(r, cat) for r in reqs], chunksize=8)

    label_rows, rec_rows, item_rows, pairs = [], [], [], []
    ix = cat.set_index("part_id")
    for r, hem, seim in results:
        # budget: 15% tidak disebut; sisanya acak relatif terhadap harga konfigurasi
        if r["use_case"] not in ("di_luar_cakupan", "perlu_klarifikasi") and (hem or seim):
            ref = (seim or hem)["total_price_idr"]
            if rng.random() < 0.85:
                r["budget_idr"] = nice_round(ref * rng.uniform(0.55, 1.7))
                r["budget_is_range"] = rng.random() < 0.15
                r["_budget_text"] = budget_phrase(rng, r["budget_idr"], r["budget_is_range"])
        if r["use_case"] in ("di_luar_cakupan", "perlu_klarifikasi"):
            r["text"] = r["text"]
            res = None
            status = r["use_case"]
        else:
            r["text"] = render_text(rng, r)
            res = recommender.choose(r, hem, seim) if (hem or seim) else dict(status="tidak_ditemukan", tier=None)
            status = res["status"]
            if status == "tidak_ditemukan":
                r["_nf"] = True
        lab = {k: v for k, v in r.items() if not k.startswith("_") and k != "text"}
        label_rows.append(lab)
        rec = dict(request_id=r["request_id"], status=status, tier=None, total_price_idr=None, budget_idr=r["budget_idr"],
                   budget_gap_idr=None, est_load_w=None, min_cores=None, min_ram_gb=None, gpu_vram_gb=None,
                   data_tb_target=None, storage_layout=None, n_parts=None, compat_errors=None, warnings=None, explanation="")
        if res and res.get("config"):
            cfg = res["config"]
            errs, warns = compatibility.check_config(cfg, ix, r["uptime"], r["allow_used"])
            rec.update(tier=res["tier"], total_price_idr=res["total_price_idr"],
                       budget_gap_idr=(r["budget_idr"] - res["total_price_idr"]) if r["budget_idr"] else None,
                       est_load_w=res["load_w"], min_cores=res["spec"]["min_cores"], min_ram_gb=res["spec"]["min_ram_gb"],
                       gpu_vram_gb=res["spec"]["gpu_vram_gb"], data_tb_target=res["spec"]["data_tb"],
                       storage_layout=res["storage_desc"], n_parts=sum(q for _, q in cfg),
                       compat_errors=len(errs), warnings="; ".join(f"{a}: {b}" for a, b in warns),
                       explanation=explain(r, res, cat))
            for p, q in cfg:
                item_rows.append(dict(request_id=r["request_id"], part_id=p, category=ix.loc[p].category,
                                      brand=ix.loc[p].brand, model=ix.loc[p].model, qty=q,
                                      unit_price_idr=int(ix.loc[p].price_idr), subtotal_idr=int(ix.loc[p].price_idr * q)))
        elif status == "tidak_ditemukan":
            rec["explanation"] = ("Tidak ada konfigurasi di katalog yang memenuhi kebutuhan dengan batasan client "
                                  "(mis. harus tower/senyap). Sarankan rackmount atau konsultasi lanjut via WhatsApp ARS.")
        elif status == "di_luar_cakupan":
            rec["explanation"] = "Permintaan di luar cakupan rekomendasi part server; arahkan ke layanan lain atau WhatsApp ARS."
        elif status == "perlu_klarifikasi":
            rec["explanation"] = ("Informasi belum cukup. Tanyakan: kegunaan server, jumlah user/beban, kapasitas data, "
                                  "harus nyala 24 jam atau tidak, dan budget.")
        rec_rows.append(rec)
        out = dict(status=status, kebutuhan={k: lab[k] for k in lab if k not in ("request_id", "style", "sector")},
                   tier=rec["tier"], total_price_idr=rec["total_price_idr"],
                   parts=[dict(part_id=p, qty=q) for p, q in (res["config"] if res and res.get("config") else [])],
                   penjelasan=rec["explanation"])
        pairs.append(dict(request_id=r["request_id"], input=r["text"], output=out))

    labels = pd.DataFrame(label_rows)
    # split stratified 70/15/15
    split = pd.Series("train", index=labels.index)
    for uc, g in labels.groupby("use_case"):
        idx = g.sample(frac=1, random_state=SEED).index
        n = len(idx); nv = round(n * 0.15)
        split[idx[:nv]] = "val"; split[idx[nv:2 * nv]] = "test"
    labels.insert(1, "split", split)
    texts = pd.DataFrame(dict(request_id=labels.request_id, request_text=[p["input"] for p in pairs]))
    channels = [rng.choice(["web_chat", "web_chat", "whatsapp", "form_konsultasi"]) for _ in range(len(texts))]
    texts["channel"] = channels
    texts["split"] = labels.split
    recs = pd.DataFrame(rec_rows)
    items = pd.DataFrame(item_rows)

    os.makedirs(RAW, exist_ok=True); os.makedirs(PROC, exist_ok=True)
    cat.to_csv(os.path.join(PROC, "parts_catalog.csv"), index=False)
    compatibility.rules_frame().to_csv(os.path.join(PROC, "compatibility_rules.csv"), index=False)
    texts.to_csv(os.path.join(PROC, "client_requests.csv"), index=False)
    labels.to_csv(os.path.join(PROC, "request_labels.csv"), index=False)
    recs.to_csv(os.path.join(PROC, "recommendations.csv"), index=False)
    items.to_csv(os.path.join(PROC, "recommendation_items.csv"), index=False)
    with open(os.path.join(PROC, "training_pairs.jsonl"), "w", encoding="utf-8") as f:
        for p, s in zip(pairs, labels.split):
            p = dict(p, split=s)
            f.write(json.dumps(p, ensure_ascii=False, default=lambda o: None if o != o else o) + "\n")
    make_raw(cat, texts, rng)
    print(recs.status.value_counts(), "\nerrors:", recs.compat_errors.fillna(0).sum())


# ------------------------------------------------------------ data mentah (kotor) untuk latihan cleaning
def make_raw(cat, texts, rng):
    raw = cat.copy()
    cat_syn = {"cpu": ["cpu", "Processor", "CPU "], "motherboard": ["motherboard", "Mobo", "MOTHERBOARD"],
               "gpu": ["gpu", "VGA", "Gpu"], "ram": ["ram", "Memory", "RAM"], "storage": ["storage", "SSD/HDD", "Storage"]}
    raw["category"] = [rng.choice(cat_syn.get(c, [c])) for c in raw.category]
    raw["brand"] = [b.upper() if rng.random() < 0.2 else (" " + b + " " if rng.random() < 0.2 else b) for b in raw.brand]
    raw["price_idr"] = [f"Rp {p:,}".replace(",", ".") if rng.random() < 0.35 else (f"{p/1e6:g} jt" if rng.random() < 0.15 else str(p))
                        for p in raw.price_idr]
    for col in ("ipmi", "plp", "psu_redundant", "low_profile", "raid_hw", "rack_mountable"):
        raw[col] = raw[col].map(lambda v: v if v != v else rng.choice(["ya", "TRUE", "1"]) if v else rng.choice(["tidak", "FALSE", "0"]))
    junk = pd.DataFrame([
        dict(part_id="ACC-001", category="aksesoris", brand="Logitech", model="Mouse M90", price_idr="85000"),
        dict(part_id="CPU-999", category="Processor", brand="Intel", model="Xeon (harga belum ada)", price_idr="0"),
        dict(part_id="STO-998", category="Storage", brand="??", model="", price_idr=""),
    ])
    dup = raw.sample(6, random_state=SEED)
    raw = pd.concat([raw, dup, junk], ignore_index=True).sample(frac=1, random_state=SEED)
    raw.to_csv(os.path.join(RAW, "parts_catalog_raw.csv"), index=False)

    tr = texts[["request_id", "request_text", "channel"]].copy()
    tr["submitted_at"] = pd.to_datetime("2026-09-01") + pd.to_timedelta(
        [rng.randint(0, 90 * 24 * 60) for _ in range(len(tr))], unit="m")
    tr["request_text"] = [("  " + t.replace(" dan ", " &amp; ", 1) + "\n") if rng.random() < 0.1 else t for t in tr.request_text]
    dup = tr.sample(25, random_state=SEED)
    junk = pd.DataFrame(dict(request_id=["REQ-90001", "REQ-90002", "REQ-90003", "REQ-90004"],
                             request_text=["test", "", "asdfgh", None], channel="web_chat",
                             submitted_at=pd.Timestamp("2026-10-01")))
    tr = pd.concat([tr, dup, junk], ignore_index=True).sample(frac=1, random_state=SEED)
    tr.to_csv(os.path.join(RAW, "client_requests_raw.csv"), index=False)


if __name__ == "__main__":
    main()

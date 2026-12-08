"""Baseline sederhana ekstraksi kebutuhan dari teks (keyword + regex).

Tujuan: patokan minimal yang harus dikalahkan model AI (NER/klasifikasi/LLM).
"""
import re

KEYWORDS = [
    ("di_luar_cakupan", r"cetak 3d|pc gaming|vps|laptop|wifi|router|jual server"),
    ("cctv_nvr", r"cctv|kamera|nvr"),
    ("ai_ml", r"\bllm\b|\bgpu\b|\bai\b|model|fine-tuning|inferensi"),
    ("game_server", r"minecraft|game|player|pemain"),
    ("virtualization", r"\bvm\b|virtual|proxmox|vmware"),
    ("dev_ci", r"gitlab|ci/cd|developer|programmer|git\b"),
    ("ad_email", r"active directory|domain|email|mail"),
    ("backup_server", r"backup"),
    ("database_erp", r"\berp\b|database|kasir|simrs|akuntansi|sistem informasi"),
    ("web_hosting", r"website|web |hosting|visitor|pengunjung"),
    ("file_server", r"file|nas\b|dokumen"),
]


def predict_use_case(text):
    t = (text or "").lower()
    for label, pat in KEYWORDS:
        if re.search(pat, t):
            return label
    return "perlu_klarifikasi"


_NUM = r"(\d+(?:[.,]\d+)?)"


def parse_budget(text):
    """Kembalikan budget (rupiah, batas atas) atau None."""
    t = (text or "").lower()
    m = re.search(r"rp\s?([\d.]{7,})", t)
    if m:
        return float(m.group(1).replace(".", ""))
    m = re.search(_NUM + r"\s*(?:juta|jt)?\s*(?:-|sampai|s/d)\s*(?:rp\s?)?" + _NUM + r"\s*(?:juta|jt)", t)
    if m:
        return float(m.group(2).replace(",", ".")) * 1e6
    m = re.search(r"(?:budget|anggaran|dana|plafon|maks)[^.\d]{0,30}?" + _NUM + r"\s*(?:juta|jt)", t)
    if m:
        return float(m.group(1).replace(",", ".")) * 1e6
    return None


def parse_uptime(text):
    t = (text or "").lower()
    return "24x7" if re.search(r"24 jam|24/7|tidak boleh mati|gak boleh mati|nyala terus tanpa", t) else "standar"

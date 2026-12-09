import asyncio
from datetime import datetime
import re
import time
from makerworld_engine import clean_and_score_designs
from playwright.async_api import async_playwright
import requests

# Ubah ke URL server API tim AI jika sudah di-deploy (misal: https://api-kalian.up.railway.app/api/sync-makerworld)
AI_SYNC_ENDPOINT = "https://gndlk6lr-8000.asse.devtunnels.ms/api/sync-makerworld"
SYNC_SECRET_KEY = "rahasia-tim-capstone-2026"
SYNC_INTERVAL_MINUTES = 2


def parse_metric(val) -> int:
  if val is None:
    return 0
  if isinstance(val, (int, float)):
    return int(val)
  s = str(val).strip().lower().replace(",", "")
  if "k" in s:
    return int(float(s.replace("k", "")) * 1000)
  if "m" in s:
    return int(float(s.replace("m", "")) * 1_000_000)
  digits = re.findall(r"\d+", s)
  return int(digits[0]) if digits else 0


async def scrape_once(target_rows: int = 180) -> list[dict]:
  collected = {}
  async with async_playwright() as p:
    # headless=False wajib agar lolos verifikasi Cloudflare di laptop lokal
    browser = await p.chromium.launch(headless=False)
    try:
      context = await browser.new_context(viewport={"width": 1366, "height": 768})
      page = await context.new_page()

      # Lapis 1: Tangkap paket JSON dari network
      async def handle_response(response):
        if response.status == 200 and "application/json" in response.headers.get(
            "content-type", ""
        ):
          try:
            data = await response.json()
            items = (
                data.get("hits")
                or data.get("designs")
                or (
                    data.get("data", {}).get("hits")
                    if isinstance(data.get("data"), dict)
                    else None
                )
            )
            if isinstance(items, list):
              for item in items:
                if not isinstance(item, dict) or "id" not in item:
                  continue
                did = str(item["id"])
                title = str(item.get("title", "")).strip()
                if not title:
                  continue
                tags_raw = item.get("tags") or []
                tags_clean = (
                    ", ".join(str(t) for t in tags_raw)
                    if isinstance(tags_raw, list)
                    else str(tags_raw)
                )
                collected[did] = {
                    "design_id": f"MW-{did}",
                    "title": title,
                    "category": str(
                        item.get("categoryName")
                        or item.get("category")
                        or "General"
                    ).strip(),
                    "tags": tags_clean,
                    "downloads": parse_metric(
                        item.get("downloadCount") or item.get("downloads")
                    ),
                    "likes": parse_metric(
                        item.get("likeCount") or item.get("likes")
                    ),
                    "makes_count": parse_metric(
                        item.get("printCount") or item.get("makes")
                    ),
                    "est_filament_gram": round(
                        float(item.get("weight") or 0.0), 1
                    ),
                    "thumbnail_url": str(
                        item.get("cover") or item.get("thumbnail") or ""
                    ).strip(),
                    "source_url": f"https://makerworld.com/en/models/{did}",
                }
          except Exception:
            pass

      page.on("response", handle_response)
      print("Membuka MakerWorld... Jika muncul verifikasi manusia, klik manual!")
      await page.goto(
          "https://makerworld.com/en/3d-models?orderBy=hotScore", timeout=60000
      )
      await page.wait_for_timeout(7000)

      for step in range(20):
        await page.mouse.wheel(0, 2200)
        await page.wait_for_timeout(1500)
        print(f"  Scroll {step+1}/20 | Terkumpul: {len(collected)} desain")
        if len(collected) >= target_rows:
          break

      # Lapis 2 (Cadangan): Baca kartu HTML langsung jika JSON kurang dari 30
      if len(collected) < 30:
        print("Menjalankan pembacaan cadangan dari kartu halaman...")
        cards = await page.evaluate("""() => {
                    const links = Array.from(document.querySelectorAll('a[href*="/models/"]'));
                    const seen = new Set();
                    const results = [];
                    for (const a of links) {
                        const match = a.href.match(/\\/models\\/(\\d+)/);
                        if (!match || seen.has(match[1])) continue;
                        const card = a.closest('div');
                        const title = (a.getAttribute('title') || a.innerText || '').trim();
                        if (!title || title.length < 3) continue;
                        seen.add(match[1]);
                        const img = card ? card.querySelector('img') : null;
                        const nums = card ? Array.from(card.querySelectorAll('span')).map(s => s.innerText.trim()).filter(t => /^\\d+(\\.\\d+)?[kKmM]?$/.test(t)) : [];
                        results.push({
                            id: match[1],
                            title: title.split('\\n')[0],
                            thumbnail_url: img ? img.src : '',
                            source_url: a.href,
                            metrics: nums
                        });
                    }
                    return results;
                }""")
        for c in cards:
          did = c["id"]
          if did not in collected:
            m = c.get("metrics", [])
            collected[did] = {
                "design_id": f"MW-{did}",
                "title": c["title"],
                "category": "General",
                "tags": "",
                "downloads": parse_metric(m[1]) if len(m) > 1 else 0,
                "likes": parse_metric(m[0]) if len(m) > 0 else 0,
                "makes_count": parse_metric(m[2]) if len(m) > 2 else 0,
                "est_filament_gram": 0.0,
                "thumbnail_url": c["thumbnail_url"],
                "source_url": c["source_url"],
            }
    finally:
      # Tutup browser setelah selesai agar RAM 8GB laptop tetap lega
      await browser.close()

  return list(collected.values())


def run_sync_cycle():
  now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  print(f"\n[{now_str}] Memulai penarikan data MakerWorld...")
  raw_data = asyncio.run(scrape_once(target_rows=180))

  if len(raw_data) < 10:
    print("[PERINGATAN] Data terlalu sedikit. Pastikan verifikasi browser diklik.")
    return

  df_clean = clean_and_score_designs(raw_data)
  df_clean.to_csv("makerworld_scrape.csv", index=False)
  print(f"[OK] {len(df_clean)} desain bersih tersimpan di makerworld_scrape.csv")

  # Kirim JSON terbaru ke server API Tim AI
  try:
    payload = {
        "updated_at": now_str,
        "records": df_clean.to_dict(orient="records"),
    }
    res = requests.post(
        AI_SYNC_ENDPOINT,
        json=payload,
        headers={"X-Sync-Key": SYNC_SECRET_KEY},
        timeout=10,
    )
    print(f"[PUSH API] Sukses kirim ke server AI! Status: {res.status_code}")
  except Exception as e:
    print(f"[INFO] Server AI belum dinyalakan ({e}). CSV cadangan sudah aman.")


if __name__ == "__main__":
  while True:
    run_sync_cycle()
    print(f"Menunggu {SYNC_INTERVAL_MINUTES} menit untuk siklus berikutnya (Ctrl+C untuk stop)...")
    time.sleep(SYNC_INTERVAL_MINUTES * 60)
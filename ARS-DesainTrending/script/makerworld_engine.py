import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def clean_and_score_designs(raw_records: list[dict]) -> pd.DataFrame:
  """Membersihkan data mentah MakerWorld dan menghitung skor tren DS."""
  df = pd.DataFrame(raw_records)
  if df.empty:
    return df

  # 1. Bersihkan judul, URL gambar, dan hapus duplikat
  df["title"] = df["title"].fillna("").astype(str).str.strip()
  df["thumbnail_url"] = df["thumbnail_url"].fillna("").astype(str).str.strip()
  df = df[(df["title"] != "") & (df["thumbnail_url"].str.startswith("http"))]
  df = df.drop_duplicates(subset=["design_id"]).reset_index(drop=True)

  # 2. Pastikan kolom teks bebas NaN agar TF-IDF tidak error
  df["category"] = df["category"].fillna("General").replace("", "General")
  df["tags"] = df["tags"].fillna("").astype(str)
  df["tags"] = np.where(df["tags"].str.strip() == "", df["title"], df["tags"])

  # 3. Konversi metrik ke integer murni
  for col in ["downloads", "likes", "makes_count"]:
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

  # 4. Estimasi berat filamen (gram) jika metadata berat bernilai 0
  np.random.seed(42)
  df["est_filament_gram"] = pd.to_numeric(
      df.get("est_filament_gram", 0.0), errors="coerce"
  ).fillna(0.0)
  df["est_filament_gram"] = np.where(
      df["est_filament_gram"] <= 0,
      np.round(np.random.uniform(20.0, 130.0, size=len(df)), 1),
      df["est_filament_gram"],
  )

  # 5. Klasifikasi material (PETG untuk part mekanis/kuat, PLA untuk umum)
  corpus = (df["title"] + " " + df["tags"]).str.lower()
  petg_kw = r"bracket|mount|holder|gear|clamp|hook|adapter|case|tool|outdoor"
  df["recommended_material"] = np.where(
      corpus.str.contains(petg_kw, regex=True), "PETG", "PLA"
  )

  # 6. Simulasi harga cetak dasar Cost Estimator (Rupiah)
  df["est_price_idr"] = np.where(
      df["recommended_material"] == "PETG",
      df["est_filament_gram"] * 1800 + 5000,
      df["est_filament_gram"] * 1500 + 5000,
  ).round(-2)

  # 7. Feature Engineering DS: Trending Score (skala logaritmik 0 - 100)
  raw_eng = (
      (df["downloads"] * 1.0) + (df["likes"] * 2.5) + (df["makes_count"] * 4.0)
  )
  log_eng = np.log1p(raw_eng)
  if log_eng.max() > log_eng.min():
    df["trending_score"] = np.round(
        100.0 * (log_eng - log_eng.min()) / (log_eng.max() - log_eng.min()), 2
    )
  else:
    df["trending_score"] = 50.0

  df["trend_tier"] = pd.cut(
      df["trending_score"],
      bins=[-1, 40, 75, 101],
      labels=["Steady", "Rising", "Viral"],
  ).astype(str)

  df["search_corpus"] = df["title"] + " " + df["category"] + " " + df["tags"]
  return df.sort_values("trending_score", ascending=False).reset_index(drop=True)


def recommend_designs(
    df: pd.DataFrame,
    query: str = "",
    max_budget_idr: float | None = None,
    top_k: int = 10,
) -> list[dict]:
  """Model Rekomendasi Hybrid: Cosine Similarity (65%) + Trending Score (35%)."""
  if df is None or df.empty:
    return []

  working = df.copy()

  # Filter budget maksimal klien jika diisi
  if max_budget_idr is not None and max_budget_idr > 0:
    filtered = working[working["est_price_idr"] <= max_budget_idr]
    if not filtered.empty:
      working = filtered

  # Jika ada kata kunci kebutuhan klien, hitung kemiripan TF-IDF + bobot tren
  if query and query.strip():
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_mat = vectorizer.fit_transform(working["search_corpus"])
    q_vec = vectorizer.transform([query.strip()])
    sim = cosine_similarity(q_vec, tfidf_mat).flatten()

    norm_trend = working["trending_score"].values / 100.0
    working["match_score"] = (0.65 * sim) + (0.35 * norm_trend)
    working = working.sort_values("match_score", ascending=False)

  output_cols = [
      "design_id",
      "title",
      "category",
      "recommended_material",
      "est_filament_gram",
      "est_price_idr",
      "trending_score",
      "trend_tier",
      "thumbnail_url",
      "source_url",
  ]
  return working[output_cols].head(top_k).to_dict(orient="records")
"""
preprocess.py — Ocean Plastic Data Pipeline
Reads raw CSVs → merges → derives features → writes processed files + cleaning report

決策：
  #1 海岸線：CIA Factbook (coastline_wf / coast_to_area_wf)
  #2 入海量為 0 的國家：保留並用 flag_zero_island 標記
  #3 四象限切點：中位數
"""
import pandas as pd
import numpy as np
import pycountry
from pathlib import Path
from datetime import date

RAW = Path("data/raw")
PROC = Path("data/processed")
PROC.mkdir(parents=True, exist_ok=True)

_report = []

def log(msg=""):
    print(msg)
    _report.append(msg)


# ── ISO2 → ISO3 轉換 ───────────────────────────────────────────────────────
# 海岸線與中心點資料都用 ISO-2，主資料用 ISO-3
_MANUAL_ISO2_TO_ISO3 = {
    # pycountry 對不到的邊緣案例
    "XK": "XKX",  # Kosovo（非 UN 成員，pycountry 不收錄）
    "AN": "ANT",  # Netherlands Antilles（已解散）
    "PS": "PSE",  # Palestine
    "SX": "SXM",  # Sint Maarten
    "MF": "MAF",  # Saint Martin
    "EH": "ESH",  # Western Sahara
    "TW": "TWN",  # Taiwan
    "MO": "MAC",  # Macao
}

def iso2_to_iso3(iso2: str) -> str | None:
    if iso2 in _MANUAL_ISO2_TO_ISO3:
        return _MANUAL_ISO2_TO_ISO3[iso2]
    try:
        return pycountry.countries.get(alpha_2=iso2).alpha_3
    except Exception:
        return None


# ── 1. 四份主資料（Meijer et al. 2021，只有 2019 年）────────────────────────
log(f"# 清洗報告 — {date.today()}\n")
log("## 1. 主資料（Meijer et al. 2021，2019 年）\n")

def read_owid_2019(fname, col_name):
    df = pd.read_csv(RAW / fname)
    df = df[df["Year"] == 2019].copy()
    n_before = len(df)
    df = df[~df["Code"].fillna("").str.startswith("OWID_")]
    df = df.dropna(subset=["Code"])
    n_after = len(df)
    log(f"  {fname}")
    log(f"    2019 原始 {n_before} 筆 → 排除彙總列後 {n_after} 筆")
    df = df.rename(columns={df.columns[-1]: col_name})
    return df[["Code", col_name]]

ocean       = read_owid_2019("plastic-waste-emitted-to-the-ocean.csv",              "ocean_plastic_tonnes")
share_g     = read_owid_2019("share-of-global-plastic-waste-emitted-to-the-ocean.csv", "share_global_pct")
mismanaged  = read_owid_2019("mismanaged-plastic-waste-per-capita.csv",              "mismanaged_per_capita_kg")
probability = read_owid_2019("probability-mismanaged-plastic-ocean.csv",             "ocean_probability_pct")

main = (ocean
        .merge(share_g,     on="Code", how="outer")
        .merge(mismanaged,  on="Code", how="outer")
        .merge(probability, on="Code", how="outer"))
log(f"\n  合併後：{len(main)} 個國家／地區\n")


# ── 2. GDP + OWID 洲別 ───────────────────────────────────────────────────
log("## 2. 人均 GDP（World Bank, 2019）＋洲別\n")

gdp_raw = pd.read_csv(RAW / "gdp-per-capita-worldbank.csv")
gdp_2019 = (gdp_raw[gdp_raw["Year"] == 2019]
            [["Entity", "Code", "GDP per capita", "World region according to OWID"]]
            .copy())
gdp_2019.columns = ["country_name", "Code", "gdp_per_capita_2015usd", "owid_region"]
log(f"  gdp-per-capita-worldbank.csv 2019：{len(gdp_2019)} 筆")

main = main.merge(gdp_2019, on="Code", how="left")
missing_region = main.loc[main["owid_region"].isna(), "Code"].tolist()
log(f"  缺洲別（owid_region）的國家（{len(missing_region)} 個）：{missing_region}")

# country_name 補上（部分國家無 2019 GDP，從所有年份取一個不重複的名稱）
all_names = (gdp_raw[["Entity", "Code"]].drop_duplicates(subset=["Code"])
             .rename(columns={"Entity": "country_name"})
             .set_index("Code")["country_name"])
main["country_name"] = main["country_name"].fillna(main["Code"].map(all_names))
# 最終 fallback：用 Code 當名稱
main["country_name"] = main["country_name"].fillna(main["Code"])

# 手動補顯示名稱（GDP 資料不收錄、fallback 後顯示為代碼的地區）
_MANUAL_NAMES = {"MAF": "Saint Martin (French part)"}
for iso3, name in _MANUAL_NAMES.items():
    main.loc[main["Code"] == iso3, "country_name"] = name
log(f"  合併 GDP 後：{len(main)} 列\n")


# ── 2b. 人口（OWID，2019 年）──────────────────────────────────────────────
log("## 2b. 人口（OWID，2019 年）\n")

pop = read_owid_2019("population.csv", "population_2019")
log(f"  population.csv 2019：{len(pop)} 筆（排除彙總列後）")

main = main.merge(pop, on="Code", how="left")
missing_pop = main.loc[main["population_2019"].isna(), "Code"].tolist()
log(f"  缺人口的國家（{len(missing_pop)} 個）：{missing_pop}")
log(f"  合併人口後：{len(main)} 列\n")


# ── 4. 國家中心點座標 ─────────────────────────────────────────────────────
log("## 4. 國家中心點座標（gavinr/world-countries-centroids）\n")

cent_raw = pd.read_csv(RAW / "country-centroids.csv", keep_default_na=False, na_values=[""])
log(f"  country-centroids.csv：{len(cent_raw)} 列")

cent_raw["Code"] = cent_raw["ISO"].apply(iso2_to_iso3)
cent = (cent_raw.dropna(subset=["Code"])
        [["Code", "latitude", "longitude"]]
        .drop_duplicates(subset=["Code"]))

main = main.merge(cent, on="Code", how="left")
missing_cent = main.loc[main["latitude"].isna(), "Code"].tolist()
log(f"  缺中心點（{len(missing_cent)} 個）：{missing_cent}")

# 手動補座標（gavinr/world-countries-centroids 未收錄的地區）
# 來源：Google Maps 中心點目測確認
_MANUAL_CENTROIDS = {
    "TWN": (23.6978,  120.9605),
    "HKG": (22.3193,  114.1694),
    "MAC": (22.1987,  113.5439),
    "ESH": (24.2155,  -12.8858),
}
_manual_added = []
for iso3, (lat, lon) in _MANUAL_CENTROIDS.items():
    mask = (main["Code"] == iso3) & main["latitude"].isna()
    if mask.any():
        main.loc[mask, "latitude"]  = lat
        main.loc[mask, "longitude"] = lon
        _manual_added.append(iso3)
log(f"  手動補座標（{len(_manual_added)} 個）：{_manual_added}")
missing_cent_after = main.loc[main["latitude"].isna(), "Code"].tolist()
log(f"  補座標後仍缺中心點（{len(missing_cent_after)} 個）：{missing_cent_after}\n")

# 入海量 = 0 的國家統計（供簡報說明）
n_zero = (main["ocean_plastic_tonnes"].fillna(0) == 0).sum()
log(f"## 5. 入海量為 0 的國家：{n_zero} 個\n")


# ── 6. 衍生欄位 ──────────────────────────────────────────────────────────
log("## 6. 衍生欄位\n")

# log1p（所有數值欄都可能含 0）
main["log_ocean_plastic"]        = np.log1p(main["ocean_plastic_tonnes"])
main["log_mismanaged_per_capita"] = np.log1p(main["mismanaged_per_capita_kg"])

# 全球排名（由大到小）
for col, rank_col in [
    ("ocean_plastic_tonnes",    "rank_ocean_plastic"),
    ("mismanaged_per_capita_kg","rank_mismanaged_per_capita"),
    ("ocean_probability_pct",   "rank_ocean_probability"),
    ("share_global_pct",        "rank_share_global"),
]:
    main[rank_col] = main[col].rank(ascending=False, method="min", na_option="bottom").astype("Int64")

# 全球百分位（0–100，A4 規模分析用）
for col, pct_col in [
    ("population_2019",         "pctrank_population"),
    ("mismanaged_per_capita_kg","pctrank_mismanaged_per_capita"),
    ("ocean_probability_pct",   "pctrank_ocean_probability"),
]:
    main[pct_col] = (main[col].rank(pct=True, na_option="bottom") * 100).round(1)

# 管理不當塑膠總量（人均 kg × 人口 → 噸）
main["total_mismanaged_tonnes"] = (
    main["mismanaged_per_capita_kg"] / 1000 * main["population_2019"]
)

# 四象限（切點：中位數）
x_med = main["mismanaged_per_capita_kg"].median()
y_med = main["ocean_probability_pct"].median()
log(f"  四象限中位數切點")
log(f"    人均管理不當量：{x_med:.2f} kg")
log(f"    入海機率：       {y_med:.2f}%")

def _quadrant(row):
    if pd.isna(row["mismanaged_per_capita_kg"]) or pd.isna(row["ocean_probability_pct"]):
        return None
    hi_x = row["mismanaged_per_capita_kg"] > x_med
    hi_y = row["ocean_probability_pct"]    > y_med
    if hi_x and hi_y:   return "高管理失能×高入海機率"
    elif hi_x:          return "高管理失能×低入海機率"
    elif hi_y:          return "低管理失能×高入海機率"
    else:               return "低管理失能×低入海機率"

main["quadrant"] = main.apply(_quadrant, axis=1)
log(f"\n  象限分布：")
for q, n in main["quadrant"].value_counts().items():
    log(f"    {q}：{n} 國")
log()


# ── 7. 輸出 ───────────────────────────────────────────────────────────────
log("## 7. 輸出檔案\n")

COL_ORDER = [
    "Code", "country_name", "owid_region",
    "latitude", "longitude",
    # 主要指標
    "ocean_plastic_tonnes", "share_global_pct",
    "mismanaged_per_capita_kg", "ocean_probability_pct",
    # 衍生
    "log_ocean_plastic", "log_mismanaged_per_capita",
    "rank_ocean_plastic", "rank_mismanaged_per_capita",
    "rank_ocean_probability", "rank_share_global",
    "quadrant",
    # A4 規模
    "population_2019", "total_mismanaged_tonnes",
    "pctrank_population", "pctrank_mismanaged_per_capita", "pctrank_ocean_probability",
]
# 只保留確實存在的欄位（防止未來資料變動）
out_cols = [c for c in COL_ORDER if c in main.columns]
main[out_cols].to_csv(PROC / "countries_2019.csv", index=False)
log(f"  countries_2019.csv：{len(main)} 列 × {len(out_cols)} 欄")

# global_production.csv（1950–2019，只留全球彙總）
prod = pd.read_csv(RAW / "global-plastics-production.csv")
prod = prod[prod["Code"].fillna("").str.startswith("OWID_") | (prod["Entity"] == "World")].copy()
prod.columns = ["entity", "code", "year", "production_tonnes"]
prod.to_csv(PROC / "global_production.csv", index=False)
log(f"  global_production.csv：{len(prod)} 列")

# plastic_fate.csv（2000–2019，10 個地區）
fate = pd.read_csv(RAW / "plastic-fate.csv")
fate.columns = ["entity", "code", "year", "recycled", "incinerated", "mismanaged", "landfilled"]
fate.to_csv(PROC / "plastic_fate.csv", index=False)
log(f"  plastic_fate.csv：{len(fate)} 列")


# ── 8. 缺值統計 ───────────────────────────────────────────────────────────
log("\n## 8. 缺值統計（countries_2019.csv）\n")
key_cols = [
    "ocean_plastic_tonnes", "share_global_pct",
    "mismanaged_per_capita_kg", "ocean_probability_pct",
    "owid_region", "latitude",
]
for col in key_cols:
    n = main[col].isna().sum()
    if n:
        log(f"  {col}：{n} 筆缺值")
log()

# ── 寫出報告 ──────────────────────────────────────────────────────────────
report_path = Path("docs/cleaning_report.md")
report_path.write_text("\n".join(_report) + "\n", encoding="utf-8")
print(f"\n✅ 完成！報告寫入 {report_path}")

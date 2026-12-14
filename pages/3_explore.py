import streamlit as st
import pandas as pd

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries = st.session_state["countries"]

GEO_TYPE_ZH = {
    "landlocked":         "內陸國",
    "island":             "島國",
    "continental_coastal":"大陸沿海國",
}

# 部分國家在 World Bank GDP 檔無名稱，直接用 Code 當 country_name，補上顯示名稱
DISPLAY_NAME_OVERRIDE = {
    "TWN": "Taiwan",
    "HKG": "Hong Kong",
    "MAC": "Macao",
    "ESH": "Western Sahara",
}

display_df = countries.copy()
display_df["country_name"] = display_df.apply(
    lambda r: DISPLAY_NAME_OVERRIDE.get(r["Code"], r["country_name"]), axis=1
)

st.title("國家探索")

# ── 國家選擇 ──────────────────────────────────────────────────────────────
all_names  = sorted(display_df["country_name"].dropna().unique().tolist())
default_idx = next(
    (i for i, n in enumerate(all_names) if "taiwan" in n.lower()), 0
)
sel_country = st.selectbox("選擇國家", all_names, index=default_idx)

row = display_df[display_df["country_name"] == sel_country].iloc[0]

st.divider()

# ── 指標卡片 ──────────────────────────────────────────────────────────────
st.subheader("各項指標（2019 年）")

def fmt(val, unit="", decimals=2):
    if pd.isna(val):
        return "無資料"
    return f"{val:,.{decimals}f}{unit}"

def rank_label(rank_val):
    if pd.isna(rank_val):
        return None
    return f"全球第 {int(rank_val)} 名"

c1, c2, c3, c4 = st.columns(4)
c1.metric("入海塑膠量",     fmt(row["ocean_plastic_tonnes"], " 噸", 0),
          delta=rank_label(row["rank_ocean_plastic"]), delta_color="off")
c2.metric("佔全球入海量",   fmt(row["share_global_pct"], "%"),
          delta=rank_label(row["rank_share_global"]), delta_color="off")
c3.metric("人均管理不當量", fmt(row["mismanaged_per_capita_kg"], " kg"),
          delta=rank_label(row["rank_mismanaged_per_capita"]), delta_color="off")
c4.metric("入海機率",       fmt(row["ocean_probability_pct"], "%"),
          delta=rank_label(row["rank_ocean_probability"]), delta_color="off")

c5, c6, c7, c8 = st.columns(4)
c5.metric("人均 GDP",        fmt(row["gdp_per_capita_2015usd"], " USD", 0))
c6.metric("海岸線（CIA）",   fmt(row["coastline_km"], " km", 0))
c7.metric("海岸線／國土比",  fmt(row["coast_to_area_ratio"], " km/km²", 4))
c8.metric("地理分類",        GEO_TYPE_ZH.get(row["geo_type"], "無資料")
                             if pd.notna(row["geo_type"]) else "無資料")

# ── 與中位數比較 dialog ───────────────────────────────────────────────────
COMPARE_COLS = {
    "ocean_plastic_tonnes":    "入海塑膠量 (噸)",
    "mismanaged_per_capita_kg":"人均管理不當量 (kg)",
    "ocean_probability_pct":   "入海機率 (%)",
    "gdp_per_capita_2015usd":  "人均 GDP (USD)",
    "coastline_km":            "海岸線 (km)",
    "coast_to_area_ratio":     "海岸線／國土比 (km/km²)",
}

@st.dialog("國家比較")
def show_comparison():
    global_med = countries[list(COMPARE_COLS.keys())].median()
    region = row.get("owid_region")

    rows = {sel_country: [row[c] for c in COMPARE_COLS.keys()]}
    rows["全球中位數"] = global_med.values.tolist()

    if pd.notna(region):
        region_med = countries[countries["owid_region"] == region][
            list(COMPARE_COLS.keys())
        ].median()
        rows[f"{region} 中位數"] = region_med.values.tolist()

    cmp_df = pd.DataFrame(rows, index=list(COMPARE_COLS.values()))

    def _fmt(v):
        try:
            return "無資料" if pd.isna(v) else f"{v:,.2f}"
        except Exception:
            return "無資料"

    # style.format 不對 None 呼叫 formatter，改用 map 先轉字串
    str_df = cmp_df.apply(lambda col: col.map(_fmt))
    st.dataframe(str_df, width="stretch")

if st.button("與中位數比較"):
    show_comparison()

st.divider()

# ── 全球排行表 ────────────────────────────────────────────────────────────
st.subheader("全球排行表")

all_regions = sorted(countries["owid_region"].dropna().unique().tolist())
sel_region  = st.selectbox("洲別", ["全部"] + all_regions)
table_base  = countries if sel_region == "全部" else countries[countries["owid_region"] == sel_region]

rank_df = (
    table_base
    .merge(
        display_df[["Code","country_name"]].rename(columns={"country_name":"_display"}),
        on="Code", how="left",
    )
    .assign(country_name=lambda d: d["_display"].fillna(d["country_name"]))
    [[
        "country_name", "owid_region",
        "ocean_plastic_tonnes", "share_global_pct",
        "mismanaged_per_capita_kg", "ocean_probability_pct",
    ]]
    .rename(columns={
        "country_name":           "國家",
        "owid_region":            "洲別",
        "ocean_plastic_tonnes":   "入海量（噸）",
        "share_global_pct":       "全球佔比（%）",
        "mismanaged_per_capita_kg":"人均管理不當量（kg）",
        "ocean_probability_pct":  "入海機率（%）",
    })
    .sort_values("入海量（噸）", ascending=False)
    .reset_index(drop=True)
)

max_ocean = rank_df["入海量（噸）"].max()
max_share = rank_df["全球佔比（%）"].max()

st.dataframe(
    rank_df,
    width="stretch",
    height=600,
    column_config={
        "入海量（噸）": st.column_config.ProgressColumn(
            "入海量（噸）",
            min_value=0, max_value=max_ocean, format="%.0f",
        ),
        "全球佔比（%）": st.column_config.ProgressColumn(
            "全球佔比（%）",
            min_value=0, max_value=max_share, format="%.2f%%",
        ),
    },
)

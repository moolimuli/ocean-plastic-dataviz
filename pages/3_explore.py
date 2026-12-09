import streamlit as st
import pandas as pd

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries = st.session_state["countries"]
filtered  = st.session_state["filtered"]

st.title("國家探索")

# ── 國家選擇 ──────────────────────────────────────────────────────────────
all_names = sorted(countries["country_name"].dropna().unique().tolist())
default_idx = next(
    (i for i, n in enumerate(all_names) if "taiwan" in n.lower() or n == "TWN"), 0
)
sel_country = st.selectbox("選擇國家", all_names, index=default_idx)

row = countries[countries["country_name"] == sel_country].iloc[0]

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
c1.metric("入海塑膠量",    fmt(row["ocean_plastic_tonnes"], " 噸", 0),
          delta=rank_label(row["rank_ocean_plastic"]), delta_color="off")
c2.metric("佔全球入海量",  fmt(row["share_global_pct"], "%"),
          delta=rank_label(row["rank_share_global"]), delta_color="off")
c3.metric("人均管理不當量", fmt(row["mismanaged_per_capita_kg"], " kg"),
          delta=rank_label(row["rank_mismanaged_per_capita"]), delta_color="off")
c4.metric("入海機率",      fmt(row["ocean_probability_pct"], "%"),
          delta=rank_label(row["rank_ocean_probability"]), delta_color="off")

c5, c6, c7, c8 = st.columns(4)
c5.metric("人均 GDP（USD）",   fmt(row["gdp_per_capita_2015usd"], "", 0))
c6.metric("海岸線（CIA）",     fmt(row["coastline_km"], " km", 0))
c7.metric("海岸線／國土比",    fmt(row["coast_to_area_ratio"], " km/km²", 4))
c8.metric("地理分類",          str(row["geo_type"]) if pd.notna(row["geo_type"]) else "無資料")

st.divider()

# ── 全球排行表 ────────────────────────────────────────────────────────────
st.subheader("全球排行表")

rank_df = (
    filtered[[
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
    use_container_width=True,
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

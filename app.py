import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="海洋塑膠污染儀表板",
    layout="wide",
)

@st.cache_data
def load_data():
    countries  = pd.read_csv("data/processed/countries_2019.csv")
    production = pd.read_csv("data/processed/global_production.csv")
    fate       = pd.read_csv("data/processed/plastic_fate.csv")
    return countries, production, fate

countries, production, fate = load_data()

# ── 側邊欄共用篩選 ─────────────────────────────────────────────────────────
st.sidebar.header("海洋塑膠污染儀表板")
st.sidebar.caption("SDG 14 ｜ 2019 年資料（Meijer et al.）")

all_regions = sorted(countries["owid_region"].dropna().unique().tolist())
selected = st.sidebar.multiselect("洲別篩選", all_regions, default=all_regions)

# 全選或空選 → 不篩選（保留 owid_region 為 NaN 的國家）
if not selected or set(selected) == set(all_regions):
    filtered = countries
else:
    filtered = countries[countries["owid_region"].isin(selected)]

st.session_state["countries"]  = countries
st.session_state["filtered"]   = filtered
st.session_state["production"] = production
st.session_state["fate"]       = fate

# ── 導覽 ──────────────────────────────────────────────────────────────────
pg = st.navigation([
    st.Page("pages/1_overview.py", title="全球概況"),
    st.Page("pages/2_causes.py",   title="成因分析"),
    st.Page("pages/3_explore.py",  title="國家探索"),
])
pg.run()

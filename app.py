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

st.sidebar.header("海洋塑膠污染儀表板")
st.sidebar.caption("SDG 14 ｜ 2019 年資料（Meijer et al.）")

st.session_state["countries"]  = countries
st.session_state["production"] = production
st.session_state["fate"]       = fate

# ── 導覽 ──────────────────────────────────────────────────────────────────
pg = st.navigation([
    st.Page("pages/1_overview.py", title="全球概況"),
    st.Page("pages/2_causes.py",   title="成因分析"),
    st.Page("pages/3_explore.py",  title="國家探索"),
])
pg.run()

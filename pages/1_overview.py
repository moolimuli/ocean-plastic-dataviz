import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries  = st.session_state["countries"]
filtered   = st.session_state["filtered"]
production = st.session_state["production"]
fate       = st.session_state["fate"]

st.title("全球概況")

# ── KPI 列 ────────────────────────────────────────────────────────────────
total_ocean = countries["ocean_plastic_tonnes"].sum()
top10_share = countries.nlargest(10, "ocean_plastic_tonnes")["share_global_pct"].sum()

prod_2019 = production[production["year"] == 2019]["production_tonnes"].values[0]
prod_2018 = production[production["year"] == 2018]["production_tonnes"].values[0]
prod_delta = (prod_2019 - prod_2018) / prod_2018 * 100

fate_2019   = fate[fate["year"] == 2019]
total_waste = fate_2019[["recycled","incinerated","mismanaged","landfilled"]].values.sum()
mismanaged_rt = fate_2019["mismanaged"].sum() / total_waste * 100 if total_waste > 0 else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("入海塑膠總量 (2019)",  f"{total_ocean/1e6:.2f} 百萬噸")
k2.metric("前 10 國佔比",         f"{top10_share:.1f}%")
k3.metric("全球塑膠產量 (2019)",  f"{prod_2019/1e6:.0f} 百萬噸",
          delta=f"{prod_delta:+.1f}% vs 2018")
k4.metric("全球管理不當比例",     f"{mismanaged_rt:.1f}%")

st.divider()

# ── 指標切換 ──────────────────────────────────────────────────────────────
METRICS = {
    "全球佔比 (%)":        "share_global_pct",
    "入海機率 (%)":        "ocean_probability_pct",
    "人均管理不當量 (kg)": "mismanaged_per_capita_kg",
}
sel_label = st.radio("指標", list(METRICS.keys()), horizontal=True)
mcol = METRICS[sel_label]

# ── 地圖 & Top 15 ─────────────────────────────────────────────────────────
left, right = st.columns([1, 1])

with left:
    st.subheader("世界分布")
    map_data = filtered.dropna(subset=["latitude", "longitude", mcol]).copy()
    max_val = map_data[mcol].max()
    if max_val > 0:
        map_data["_size"] = (map_data[mcol] / max_val * 49000 + 1000).clip(lower=1000)
    else:
        map_data["_size"] = 5000
    st.map(map_data, latitude="latitude", longitude="longitude", size="_size")

with right:
    st.subheader("Top 15 國家")
    top15 = filtered.dropna(subset=[mcol]).nlargest(15, mcol)
    t_bar, t_tree = st.tabs(["長條圖", "Treemap"])
    with t_bar:
        # 以選取的中文指標名作為欄位名，讓 y 軸顯示正確
        bar_df = top15.set_index("country_name")[[mcol]].rename(columns={mcol: sel_label})
        st.bar_chart(bar_df)
    with t_tree:
        fig = px.treemap(
            top15, path=["country_name"], values=mcol,
            color=mcol, color_continuous_scale="Reds",
            labels={mcol: sel_label},
        )
        st.plotly_chart(fig, width="stretch")

st.divider()

# ── 趨勢圖 ────────────────────────────────────────────────────────────────
t_prod, t_fate = st.tabs(["全球塑膠產量 (1950–2019)", "塑膠處理方式 (2000–2019)"])

with t_prod:
    st.caption("資料來源：Our World in Data；單位：公噸")
    prod_chart = production.set_index("year")[["production_tonnes"]].rename(
        columns={"production_tonnes": "全球塑膠產量 (噸)"}
    )
    st.line_chart(prod_chart)

with t_fate:
    st.caption("資料為地區層級（非國家），僅供背景參考")
    regions = sorted(fate["entity"].unique().tolist())
    sel_region = st.selectbox("地區", regions)
    fate_region = (
        fate[fate["entity"] == sel_region]
        .set_index("year")[["recycled","incinerated","mismanaged","landfilled"]]
        .rename(columns={
            "recycled":    "回收",
            "incinerated": "焚化",
            "mismanaged":  "管理不當",
            "landfilled":  "掩埋",
        })
    )
    st.area_chart(fate_region)

import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

if "filtered" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

filtered  = st.session_state["filtered"]

st.title("成因分析")

# ── H2 四象限散點圖 ───────────────────────────────────────────────────────
st.subheader("H2　管理失能 × 入海機率（四象限）")
st.caption("點大小 = log(入海塑膠量)，顏色 = 象限分類")

quad_data = filtered.dropna(subset=["mismanaged_per_capita_kg","ocean_probability_pct","quadrant"])
st.scatter_chart(
    quad_data,
    x="mismanaged_per_capita_kg",
    y="ocean_probability_pct",
    size="log_ocean_plastic",
    color="quadrant",
)

st.divider()

# ── 分布直方圖（log 轉換）─────────────────────────────────────────────────
st.subheader("指標分布（log 轉換後）")
st.caption("分布極度偏斜，取 log 後才能看出結構")

h_left, h_right = st.columns(2)

def draw_histogram(col_name, caption):
    data = filtered[col_name].dropna()
    counts, bins = np.histogram(data, bins=20)
    bin_labels = [f"{b:.1f}" for b in bins[:-1]]
    st.caption(caption)
    st.bar_chart(pd.DataFrame({"國家數": counts}, index=bin_labels))

with h_left:
    draw_histogram("log_mismanaged_per_capita", "人均管理不當量（log1p kg）")

with h_right:
    draw_histogram("log_ocean_plastic", "入海塑膠量（log1p 噸）")

st.divider()

# ── H3 人均 GDP × 管理不當量 ─────────────────────────────────────────────
st.subheader("H3　經濟發展 × 管理失能（倒 U 型假設）")
st.caption("x 軸：log(人均 GDP)；y 軸：人均管理不當量（kg）；顏色：洲別")

gdp_data = filtered.dropna(subset=["log_gdp_per_capita","mismanaged_per_capita_kg"])
st.scatter_chart(
    gdp_data,
    x="log_gdp_per_capita",
    y="mismanaged_per_capita_kg",
    color="owid_region",
)

st.divider()

# ── H5 海岸線密度 × 入海機率 ─────────────────────────────────────────────
st.subheader("H5　海岸線密度 × 入海機率")

coast_left, coast_right = st.columns(2)

with coast_left:
    st.caption("散點圖：海岸線／國土比 × 入海機率，顏色 = 地理分類")
    coast_data = filtered.dropna(subset=["coast_to_area_ratio","ocean_probability_pct"])
    st.scatter_chart(
        coast_data,
        x="coast_to_area_ratio",
        y="ocean_probability_pct",
        color="geo_type",
    )

with coast_right:
    st.caption("箱型圖：地理分類 × 入海機率")
    box_data = filtered.dropna(subset=["ocean_probability_pct","geo_type"])
    fig = px.box(
        box_data, x="geo_type", y="ocean_probability_pct",
        color="geo_type",
        labels={
            "geo_type": "地理分類",
            "ocean_probability_pct": "入海機率（%）",
        },
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

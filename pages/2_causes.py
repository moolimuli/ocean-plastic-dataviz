import streamlit as st
import pandas as pd
import plotly.express as px

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries = st.session_state["countries"]

GEO_TYPE_ZH = {
    "landlocked":         "內陸國",
    "island":             "島國",
    "continental_coastal":"大陸沿海國",
}

st.title("成因分析")

# ── H2 四象限散點圖 ───────────────────────────────────────────────────────
st.subheader("H2　管理失能 × 入海機率（四象限）")
st.markdown("**污染嚴重的國家，是因為管理差，還是因為地形容易入海？**")
st.caption("右上象限「雙高」37 國佔全球入海量 58.3%；虛線為各軸中位數，點大小 = 入海量。")

quad_df = countries.dropna(
    subset=["mismanaged_per_capita_kg", "ocean_probability_pct", "quadrant"]
).copy()
# 最小泡泡調高，避免出現幾乎看不見的點
quad_df["_size"] = quad_df["log_ocean_plastic"].fillna(0).clip(lower=2.0)

med_x = quad_df["mismanaged_per_capita_kg"].median()
med_y = quad_df["ocean_probability_pct"].median()
# x 軸截到第 97 百分位，避免少數極端值壓縮大多數國家
x_cap = quad_df["mismanaged_per_capita_kg"].quantile(0.97)

fig_h2 = px.scatter(
    quad_df,
    x="mismanaged_per_capita_kg",
    y="ocean_probability_pct",
    size="_size",
    color="quadrant",
    hover_name="country_name",
    size_max=55,
    log_y=True,          # y 軸 log：入海機率分布極度偏斜，取 log 後各象限才看得清
    range_x=[0, x_cap],  # 截掉右側極端值（如菲律賓 37 kg 仍可 hover 看到）
    color_discrete_map={
        "高管理失能×高入海機率": "#e41a1c",
        "高管理失能×低入海機率": "#ff7f00",
        "低管理失能×高入海機率": "#377eb8",
        "低管理失能×低入海機率": "#4daf4a",
    },
    labels={
        "mismanaged_per_capita_kg": "人均管理不當量 (kg)",
        "ocean_probability_pct":    "入海機率 (%, log scale)",
        "quadrant":                 "象限",
        "_size":                    "log(入海塑膠量)",
    },
    height=580,
)
fig_h2.add_vline(
    x=med_x, line_dash="dash", line_color="gray",
    annotation_text=f"管理失能中位數 {med_x:.1f} kg",
    annotation_position="top right",
)
fig_h2.add_hline(
    y=med_y, line_dash="dash", line_color="gray",
    annotation_text=f"入海機率中位數 {med_y:.2f}%",
    annotation_position="bottom left",
)
# 四象限角落標籤
for text, px_pos, py_pos, xanchor, yanchor in [
    ("高管理失能×高入海機率", 0.97, 0.97, "right", "top"),
    ("低管理失能×高入海機率", 0.03, 0.97, "left",  "top"),
    ("高管理失能×低入海機率", 0.97, 0.03, "right", "bottom"),
    ("低管理失能×低入海機率", 0.03, 0.03, "left",  "bottom"),
]:
    fig_h2.add_annotation(
        text=text, xref="paper", yref="paper",
        x=px_pos, y=py_pos, xanchor=xanchor, yanchor=yanchor,
        showarrow=False, font=dict(size=11, color="gray"),
        bgcolor="rgba(255,255,255,0.75)", borderpad=4,
    )
fig_h2.update_layout(legend_title_text="象限")
st.plotly_chart(fig_h2, width="stretch")

st.divider()

# ── H3 經濟發展 × 管理失能 ───────────────────────────────────────────────
st.subheader("H3　經濟發展 × 管理失能")
st.markdown("**越有錢的國家，廢棄物管理越好嗎？**")
st.caption("高所得中位數（0.5 kg）遠低於低中所得（約 10 kg）；倒 U 型假設不成立，呈單調負相關。")

gdp_valid = countries.dropna(
    subset=["gdp_per_capita_2015usd", "mismanaged_per_capita_kg"]
).copy()
gdp_valid["GDP 分組"] = pd.qcut(
    gdp_valid["gdp_per_capita_2015usd"], q=3,
    labels=["低所得", "中所得", "高所得"],
)
# log scale：高所得中位數僅 0.5 kg，線性尺度下會被低所得（max 69 kg）壓扁
gdp_valid["_y"] = gdp_valid["mismanaged_per_capita_kg"].clip(lower=0.001)
fig_h3 = px.box(
    gdp_valid, x="GDP 分組", y="_y",
    color="GDP 分組",
    log_y=True,
    labels={"_y": "人均管理不當量 (kg，log scale)"},
    category_orders={"GDP 分組": ["低所得", "中所得", "高所得"]},
)
fig_h3.update_layout(showlegend=False)
st.plotly_chart(fig_h3, width="stretch")

st.divider()

# ── H5 海岸線密度 × 入海機率 ─────────────────────────────────────────────
st.subheader("H5　地理位置 × 入海機率")
st.markdown("**島國比大陸沿海國更容易讓塑膠流入海洋嗎？**")
st.caption("島國入海機率中位數（3.5%）約為大陸沿海國（0.36%）的 10 倍；內陸國不納入比較。")

box_coast = (
    countries
    .dropna(subset=["ocean_probability_pct", "geo_type"])
    .query("geo_type != 'landlocked'")
    .copy()
)
box_coast["地理分類"] = box_coast["geo_type"].map(GEO_TYPE_ZH)
box_coast["_y"] = box_coast["ocean_probability_pct"].clip(lower=0.001)
fig_h5 = px.box(
    box_coast, x="地理分類", y="_y",
    color="地理分類",
    log_y=True,
    labels={"_y": "入海機率 (%, log scale)"},
    category_orders={"地理分類": ["大陸沿海國", "島國"]},
)
fig_h5.update_layout(showlegend=False)
st.plotly_chart(fig_h5, width="stretch")

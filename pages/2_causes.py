import streamlit as st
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

# ── 規模分析：三因素百分位 ────────────────────────────────────────────────
st.subheader("三因素分析：規模、管理、地理")
st.markdown("**為什麼是這些國家？人口規模、廢棄物管理能力、地形條件各扮演什麼角色？**")
st.caption("長條＝全球百分位（0–100），越長代表該因素越突出。")

top10_scale = (
    countries
    .dropna(subset=["ocean_plastic_tonnes",
                    "pctrank_population",
                    "pctrank_mismanaged_per_capita",
                    "pctrank_ocean_probability"])
    .nlargest(10, "ocean_plastic_tonnes")
    [["country_name", "pctrank_population",
      "pctrank_mismanaged_per_capita", "pctrank_ocean_probability"]]
    .rename(columns={
        "pctrank_population":            "人口",
        "pctrank_mismanaged_per_capita": "人均管理不當量",
        "pctrank_ocean_probability":     "入海機率",
    })
    .set_index("country_name")
)

st.bar_chart(
    top10_scale,
    horizontal=True,
    sort=False,
    stack=False,
    color=["#0077BB", "#EE7733", "#AA3377"],
    x_label="全球百分位（0–100）",
    y_label="國家（依入海量由大到小）",
)

st.divider()

# ── H2 四象限散點圖 ───────────────────────────────────────────────────────
st.subheader("H2　管理失能 × 入海機率（四象限）")
st.markdown("**污染嚴重的國家，是因為管理差，還是因為地形容易入海？**")

quad_df = countries.dropna(
    subset=["mismanaged_per_capita_kg", "ocean_probability_pct", "quadrant"]
).copy()
quad_df["_size"] = quad_df["log_ocean_plastic"].fillna(0).clip(lower=2.0)

n_zero_prob = (quad_df["ocean_probability_pct"] == 0).sum()
quad_plot   = quad_df[quad_df["ocean_probability_pct"] > 0].copy()

med_x = quad_df["mismanaged_per_capita_kg"].median()
med_y = quad_df["ocean_probability_pct"].median()
x_cap = quad_df["mismanaged_per_capita_kg"].quantile(0.97)

zero_note = f"排除 {n_zero_prob} 個入海機率為 0 的國家；" if n_zero_prob > 0 else ""
st.caption(
    f"{zero_note}右上象限「雙高」37 國佔全球入海量 58.3%；"
    f"管理失能中位數 {med_x:.1f} kg、入海機率中位數 {med_y:.2f}%；"
    "點大小 = log(入海量)；入海機率是國家平均值，未依垃圾位置加權（見 Q&A）。"
)
fig_h2 = px.scatter(
    quad_plot,
    x="mismanaged_per_capita_kg",
    y="ocean_probability_pct",
    size="_size",
    color="quadrant",
    hover_name="country_name",
    size_max=55,
    log_y=True,
    range_x=[0, x_cap],
    color_discrete_map={
        "高管理失能×高入海機率": "#e63946",
        "高管理失能×低入海機率": "#999999",
        "低管理失能×高入海機率": "#aaaaaa",
        "低管理失能×低入海機率": "#cccccc",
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

# ── H3 所得分組 × 管理失能 ───────────────────────────────────────────────
st.subheader("H3　所得分組 × 管理失能")
st.markdown("**越有錢的國家，廢棄物管理越好嗎？**")
st.caption(
    "資料來源：World Bank 官方所得分組（2019 年）。"
    "高所得中位數（0.46 kg）遠低於其他三組（約 10 kg），倒 U 型假設不成立；"
    "低、中低、中高所得的中位數差距有限，高所得後才出現跳躍式下降。"
)

INCOME_ORDER = ["低所得", "中低所得", "中高所得", "高所得"]
wb_valid = (
    countries
    .dropna(subset=["wb_income_group", "mismanaged_per_capita_kg"])
    .copy()
)
wb_valid["_y"] = wb_valid["mismanaged_per_capita_kg"].clip(lower=0.001)
n_map = wb_valid.groupby("wb_income_group").size()
wb_valid["所得分組"] = wb_valid["wb_income_group"].apply(
    lambda g: f"{g}<br>(n={n_map[g]})"
)
order_with_n = [f"{g}<br>(n={n_map.get(g, 0)})" for g in INCOME_ORDER]

fig_h3 = px.box(
    wb_valid, x="所得分組", y="_y",
    log_y=True,
    labels={"_y": "人均管理不當量 (kg，log scale)", "所得分組": "所得組別"},
    category_orders={"所得分組": order_with_n},
    height=460,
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

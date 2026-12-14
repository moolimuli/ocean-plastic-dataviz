import streamlit as st
import plotly.express as px

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries = st.session_state["countries"]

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
    "點大小 = log(入海量)；入海機率是國家平均值，未依垃圾位置加權（見 Q&A）；"
    "x 軸人均管理不當量約一半國家由 GDP 推算（Lebreton & Andrady 2019），部分反映所得水準，不完全是實際管理狀況。"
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

import streamlit as st
import plotly.express as px

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries = st.session_state["countries"]

st.title("成因分析")

# ── 規模分析：二因素百分位 ────────────────────────────────────────────────
st.subheader("三因素分析：規模、管理、地理")
st.markdown("**為什麼是這些國家？人口規模、廢棄物管理能力、地形條件各扮演什麼角色？**")

top10_raw = (
    countries
    .dropna(subset=["ocean_plastic_tonnes",
                    "pctrank_mismanaged_per_capita",
                    "pctrank_ocean_probability"])
    .nlargest(10, "ocean_plastic_tonnes")
    .copy()
)

pop_rank_map = (
    countries.dropna(subset=["population_2019"])
    .assign(pop_rank=lambda df: df["population_2019"]
            .rank(ascending=False, method="min").astype(int))
    .set_index("Code")["pop_rank"]
    .to_dict()
)

top10_raw["label"] = top10_raw.apply(
    lambda r: f"{r['country_name']}（人口第 {pop_rank_map.get(r['Code'], '?')}）",
    axis=1,
)

top10_chart = (
    top10_raw.set_index("label")
    [["pctrank_mismanaged_per_capita", "pctrank_ocean_probability"]]
    .rename(columns={
        "pctrank_mismanaged_per_capita": "人均管理不當量",
        "pctrank_ocean_probability":     "入海機率",
    })
)

n_top10pct_pop = int((top10_raw["pctrank_population"].fillna(0) >= 90).sum())

col_chart, col_note = st.columns([3, 2])

with col_chart:
    st.caption(
        f"前 10 大排放國中，{n_top10pct_pop} 國人口在全球前 10%；"
        "長條＝全球百分位（0–100）。"
    )
    chart_melt = (
        top10_raw[["label", "pctrank_mismanaged_per_capita", "pctrank_ocean_probability"]]
        .rename(columns={
            "pctrank_mismanaged_per_capita": "人均管理不當量",
            "pctrank_ocean_probability":     "入海機率",
        })
        .melt(id_vars="label", var_name="指標", value_name="全球百分位")
    )
    # 升序排列讓 Nigeria（入海量最小）先出現 → Plotly 預設放最底
    # Philippines（最大）最後出現 → 自動在最頂
    chart_melt = (
        top10_raw
        .sort_values("ocean_plastic_tonnes", ascending=True)
        [["label", "pctrank_mismanaged_per_capita", "pctrank_ocean_probability"]]
        .rename(columns={
            "pctrank_mismanaged_per_capita": "人均管理不當量",
            "pctrank_ocean_probability":     "入海機率",
        })
        .melt(id_vars="label", var_name="指標", value_name="全球百分位")
    )
    fig_bar = px.bar(
        chart_melt,
        x="全球百分位",
        y="label",
        color="指標",
        orientation="h",
        barmode="group",
        color_discrete_map={"人均管理不當量": "#0077BB", "入海機率": "#EE7733"},
        category_orders={"指標": ["人均管理不當量", "入海機率"]},
        height=420,
    )
    fig_bar.update_layout(
        yaxis={"title": ""},
        xaxis={"title": "全球百分位（0–100）"},
        margin=dict(l=230, r=20, t=10, b=40),
        legend={"title": ""},
    )
    st.plotly_chart(fig_bar, width="stretch")

with col_note:
    cats = {
        "管理與地形都突出":          [],
        "管理為主":                   [],
        "地形為主":                   [],
        "規模為主（兩項皆未達 75）": [],
    }
    for _, row in top10_raw.iterrows():
        mgmt_hi = row["pctrank_mismanaged_per_capita"] >= 75
        geo_hi  = row["pctrank_ocean_probability"] >= 75
        name    = row["country_name"]
        if mgmt_hi and geo_hi:
            cats["管理與地形都突出"].append(name)
        elif mgmt_hi:
            cats["管理為主"].append(name)
        elif geo_hi:
            cats["地形為主"].append(name)
        else:
            cats["規模為主（兩項皆未達 75）"].append(name)
    for label, names in cats.items():
        if names:
            st.markdown(f"**{label}：** {'，'.join(names)}")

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

sel_code = st.session_state.get("selected_country_code")
sel_name = None
if sel_code and sel_code in quad_plot["Code"].values:
    sel_name = quad_plot[quad_plot["Code"] == sel_code]["country_name"].values[0]

if sel_name:
    quad_plot["_group"] = quad_plot["Code"].apply(
        lambda c: sel_name if c == sel_code else "其他國家"
    )
    color_map    = {sel_name: "#e63946", "其他國家": "#dddddd"}
    legend_title = "選取國家"
else:
    quad_plot["_group"] = quad_plot["quadrant"]
    color_map = {
        "高管理失能×高入海機率": "#e63946",
        "高管理失能×低入海機率": "#999999",
        "低管理失能×高入海機率": "#aaaaaa",
        "低管理失能×低入海機率": "#cccccc",
    }
    legend_title = "象限"

zero_note = f"排除 {n_zero_prob} 個入海機率為 0 的國家；" if n_zero_prob > 0 else ""
highlight_note = f"目前標示：{sel_name}（來自分頁 3 選取）；" if sel_name else ""
st.caption(
    f"{zero_note}{highlight_note}"
    "右上象限「雙高」37 國佔全球入海量 58.3%；兩軸 log scale，切點線 = 中位數；"
    "入海機率為國家平均（未加權）、人均管理不當量約半數由 GDP 推算（Lebreton & Andrady 2019）。"
)
fig_h2 = px.scatter(
    quad_plot,
    x="mismanaged_per_capita_kg",
    y="ocean_probability_pct",
    size="_size",
    color="_group",
    hover_name="country_name",
    size_max=55,
    log_x=True,
    log_y=True,
    color_discrete_map=color_map,
    category_orders={"_group": list(color_map.keys())},
    labels={
        "mismanaged_per_capita_kg": "人均管理不當量（kg，log scale）",
        "ocean_probability_pct":    "入海機率（%，log scale）",
        "_group":                   legend_title,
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
fig_h2.update_layout(legend_title_text=legend_title)
st.plotly_chart(fig_h2, width="stretch")

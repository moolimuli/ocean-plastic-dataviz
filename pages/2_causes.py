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


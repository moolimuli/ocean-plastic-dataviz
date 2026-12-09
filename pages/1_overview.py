import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries  = st.session_state["countries"]
production = st.session_state["production"]
fate       = st.session_state["fate"]

st.title("海洋塑膠污染儀表板")
st.caption("SDG 14 ｜ 2019 年資料（Meijer et al.）")

# ── KPI 列 ────────────────────────────────────────────────────────────────
total_ocean = countries["ocean_plastic_tonnes"].sum()
top10_share = countries.nlargest(10, "ocean_plastic_tonnes")["share_global_pct"].sum()

prod_2019 = production[production["year"] == 2019]["production_tonnes"].values[0]
prod_2018 = production[production["year"] == 2018]["production_tonnes"].values[0]
prod_delta = (prod_2019 - prod_2018) / prod_2018 * 100

fate_world_2019 = fate[(fate["year"] == 2019) & (fate["entity"] == "World")]
total_waste   = fate_world_2019[["recycled","incinerated","mismanaged","landfilled"]].values.sum()
mismanaged_rt = fate_world_2019["mismanaged"].sum() / total_waste * 100 if total_waste > 0 else 0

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
st.subheader("全球概況")
st.markdown("**海洋塑膠污染集中在哪些國家？**")
sel_label = st.radio("指標", list(METRICS.keys()), horizontal=True)
mcol = METRICS[sel_label]

# ── 地圖 & Top 15 ─────────────────────────────────────────────────────────
left, right = st.columns([1, 1])

with left:
    st.subheader("世界分布")
    map_data = countries.dropna(subset=["latitude", "longitude", mcol]).copy()
    max_val = map_data[mcol].max()
    if max_val > 0:
        map_data["_size"] = (map_data[mcol] / max_val * 49000 + 1000).clip(lower=1000)
    else:
        map_data["_size"] = 5000

    q33 = map_data[mcol].quantile(0.33)
    q67 = map_data[mcol].quantile(0.67)

    def _map_color(v):
        if pd.isna(v) or v == 0:
            return [160, 160, 160, 80]
        elif v <= q33:
            return [65, 182, 196, 160]
        elif v <= q67:
            return [255, 165, 0, 200]
        else:
            return [215, 25, 28, 220]

    map_data["_color"] = map_data[mcol].apply(_map_color)
    st.caption(
        f"顏色三等分（{sel_label}）：🔵 藍綠 ≤ {q33:.2f}　🟠 橙 ≤ {q67:.2f}　🔴 紅 > {q67:.2f}"
    )
    st.map(map_data, latitude="latitude", longitude="longitude",
           size="_size", color="_color")

with right:
    st.subheader("Top 15 國家")
    top15 = countries.dropna(subset=[mcol]).nlargest(15, mcol)
    t_bar, t_tree = st.tabs(["長條圖", "Treemap"])
    with t_bar:
        fig_bar = px.bar(
            top15, x="country_name", y=mcol,
            labels={"country_name": "國家", mcol: sel_label},
            category_orders={"country_name": top15["country_name"].tolist()},
        )
        fig_bar.update_layout(xaxis_tickangle=-40)
        st.plotly_chart(fig_bar, width="stretch")
    with t_tree:
        top15_share = countries.dropna(subset=["share_global_pct"]).nlargest(15, "share_global_pct")
        fig_tree = px.treemap(
            top15_share, path=["country_name"], values="share_global_pct",
            color="share_global_pct", color_continuous_scale="Reds",
            labels={"share_global_pct": "全球佔比 (%)"},
        )
        st.caption("面積與顏色 = 全球入海塑膠佔比；不隨上方指標切換")
        st.plotly_chart(fig_tree, width="stretch")

st.divider()

# ── 產量 vs 廢棄物處理（2000–2019）────────────────────────────────────────
st.subheader("全球塑膠產量 vs 廢棄物處理方式（2000–2019）")
st.markdown("**我們處理塑膠的速度跟得上生產速度嗎？**")
st.caption("虛線 = 全球塑膠產量；堆疊面積 = 廢棄物去向（管理不當為橙色）；單位：百萬噸。")

FATE_COLS = {
    "landfilled": "掩埋",
    "mismanaged": "管理不當",
    "incinerated": "焚化",
    "recycled":   "回收",
}
FATE_COLORS = {
    "landfilled": "#4393c3",
    "mismanaged": "#f4a582",
    "incinerated": "#92c5de",
    "recycled":   "#74c476",
}

fate_world = fate[fate["entity"] == "World"].sort_values("year")
prod_2000  = production[production["year"] >= 2000].sort_values("year")

# 最大量排最下層
col_order = (
    fate_world[list(FATE_COLS.keys())].mean()
    .sort_values(ascending=False).index.tolist()
)

years_fate = fate_world["year"].astype(str).tolist()
years_prod = prod_2000["year"].astype(str).tolist()

fig_trend = go.Figure()
for col in col_order:
    fig_trend.add_trace(go.Scatter(
        x=years_fate,
        y=fate_world[col] / 1e6,
        name=FATE_COLS[col],
        stackgroup="waste",
        line=dict(width=0.5),
        fillcolor=FATE_COLORS[col],
        hovertemplate="%{y:.1f} 百萬噸<extra>" + FATE_COLS[col] + "</extra>",
    ))

fig_trend.add_trace(go.Scatter(
    x=years_prod,
    y=prod_2000["production_tonnes"] / 1e6,
    name="全球塑膠產量",
    mode="lines",
    line=dict(color="black", width=2.5, dash="dash"),
    hovertemplate="%{y:.0f} 百萬噸<extra>全球塑膠產量</extra>",
))

fig_trend.update_layout(
    xaxis_title="年份",
    yaxis_title="百萬噸",
    legend_title_text="類別",
    hovermode="x unified",
)
st.plotly_chart(fig_trend, width="stretch")

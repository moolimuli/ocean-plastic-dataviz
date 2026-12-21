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
prod_1950 = production[production["year"] == 1950]["production_tonnes"].values[0]
prod_mult = prod_2019 / prod_1950

fate_world_2019 = fate[(fate["year"] == 2019) & (fate["entity"] == "World")]
total_waste   = fate_world_2019[["recycled","incinerated","mismanaged","landfilled"]].values.sum()
mismanaged_rt = fate_world_2019["mismanaged"].sum() / total_waste * 100 if total_waste > 0 else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("全球入海塑膠總量（2019）", f"{total_ocean/1e6:.2f} 百萬噸")
k2.metric("全球前 10 國佔比",        f"{top10_share:.1f}%")
k3.metric("全球塑膠產量（2019）",    f"{prod_2019/1e6:.0f} 百萬噸",
          delta=f"1950 年以來成長 {prod_mult:.0f} 倍",
          delta_color="off")
k4.metric("全球管理不當比例",        f"{mismanaged_rt:.1f}%")

st.divider()

# ── 指標切換 ──────────────────────────────────────────────────────────────
METRICS = {
    "全球佔比（%）":        "share_global_pct",
    "入海機率（%）":        "ocean_probability_pct",
    "人均管理不當量（kg）": "mismanaged_per_capita_kg",
}
with st.container(border=True):
    st.subheader("全球概況")
    st.markdown("**海洋塑膠污染集中在哪些國家？**")
    sel_label = st.radio("指標", list(METRICS.keys()), horizontal=True)
    mcol = METRICS[sel_label]

    # ── 地圖 & Top 15 ─────────────────────────────────────────────────────
    left, right = st.columns([1, 1])

    with left:
        st.subheader("世界分布")
        map_data = (
            countries
            .dropna(subset=["latitude", "longitude", mcol])
            .query(f"`{mcol}` > 0")
            .copy()
        )
        max_val = map_data[mcol].max()

        map_data["_size"] = (map_data[mcol] / max_val).pow(0.5) * 700000 + 100000

        def _map_color(v):
            norm = (v / max_val) ** 0.5
            g = int(150 * (1 - norm))
            a = int(100 + 130 * norm)
            return [255, g, 0, a]

        map_data["_color"] = map_data[mcol].apply(_map_color)
        n_zero = (countries[mcol].fillna(0) == 0).sum()
        st.caption(
            f"點大小 ∝ √{sel_label}（面積正比數值）；顏色橙→紅依數值深淺；"
            f"{n_zero} 個零值國家不顯示。"
        )
        st.map(map_data, latitude="latitude", longitude="longitude",
               size="_size", color="_color")

    with right:
        st.subheader("Top 15 國家")
        top15 = countries.dropna(subset=[mcol]).nlargest(15, mcol)
        t_bar, t_tree, t_hist = st.tabs(["長條圖", "Treemap", "分布直方圖"])
        with t_bar:
            bar_df = top15.set_index("country_name")[[mcol]]
            st.bar_chart(bar_df, sort=f"-{mcol}", horizontal=True,
                         x_label=sel_label, y_label="國家")
        with t_tree:
            top15_share = countries.dropna(subset=["share_global_pct"]).nlargest(15, "share_global_pct")
            top15_pct   = top15_share["share_global_pct"].sum()
            others_pct  = countries["share_global_pct"].sum() - top15_pct
            others_row  = pd.DataFrame([{"country_name": f"其他國家（{others_pct:.1f}%）",
                                          "share_global_pct": others_pct}])
            treemap_df  = pd.concat(
                [top15_share[["country_name", "share_global_pct"]], others_row],
                ignore_index=True,
            )
            fig_tree = px.treemap(
                treemap_df, path=["country_name"], values="share_global_pct",
                color="share_global_pct", color_continuous_scale="Reds",
                labels={"share_global_pct": "全球佔比（%）"},
            )
            st.caption(
                f"面積與顏色 = 全球入海塑膠佔比；"
                f"前 15 國合計 {top15_pct:.1f}%，「其他國家」區塊為其餘 {others_pct:.1f}%（彙總）；"
                "不隨上方指標切換"
            )
            st.plotly_chart(fig_tree, width="stretch")
        with t_hist:
            hist_base = (
                countries
                .dropna(subset=["ocean_plastic_tonnes"])
                .query("ocean_plastic_tonnes > 0")
                .copy()
            )
            _bins   = [0, 10, 100, 1_000, 10_000, 100_000, 1_000_000]
            _labels = ["0–10", "10–100", "100–1K", "1K–10K", "10K–100K", "> 100K"]
            hist_base["bin"] = pd.cut(
                hist_base["ocean_plastic_tonnes"], bins=_bins,
                labels=_labels, include_lowest=True,
            )
            counts = hist_base["bin"].value_counts().sort_index().rename("國家數")
            st.caption(
                f"入海量 > 0 的 {len(hist_base)} 個國家（排除 0 值與缺值）；"
                "峰值在 100–1,000 噸，> 10 萬噸僅 2 國（菲律賓、馬來西亞），呈長尾分布。"
            )
            st.bar_chart(
                pd.DataFrame(counts),
                x_label="入海量（噸）",
                y_label="國家數",
            )

st.divider()

# ── 產量 & 廢棄物處理（tabs）─────────────────────────────────────────────
st.subheader("全球塑膠：產量與廢棄物處理方式")
st.markdown("**我們處理塑膠的速度跟得上生產速度嗎？**")

FATE_COLS = {"landfilled": "掩埋", "mismanaged": "管理不當",
             "incinerated": "焚化", "recycled": "回收"}

t_combined, t_fate = st.tabs(["全球：產量 vs 處理", "各地區處理方式"])

with t_combined:
    fate_world = (
        fate[(fate["entity"] == "World") & fate["year"].between(2000, 2019)]
        .sort_values("year")
    )
    prod_world = (
        production[(production["entity"] == "World") & production["year"].between(2000, 2019)]
        .sort_values("year")
    )
    fig_comb = go.Figure()
    for col, label in FATE_COLS.items():
        fig_comb.add_trace(go.Scatter(
            x=fate_world["year"], y=fate_world[col] / 1e6,
            name=label, stackgroup="waste", mode="none",
        ))
    fig_comb.add_trace(go.Scatter(
        x=prod_world["year"], y=prod_world["production_tonnes"] / 1e6,
        name="塑膠產量", mode="lines",
        line=dict(color="black", width=2),
    ))
    fig_comb.update_layout(yaxis_title="百萬噸", xaxis_title="年份", legend_title="")
    st.caption("廢棄物量低於產量，因部分塑膠製品使用多年後才成為廢棄物。")
    st.plotly_chart(fig_comb, width="stretch")

with t_fate:
    regions = sorted(r for r in fate["entity"].unique() if r != "World")
    col_rgn, col_view = st.columns([3, 1])
    with col_rgn:
        sel_fate_region = st.selectbox("地區", regions)
    with col_view:
        view_mode = st.radio("單位", ["噸數", "比例"], horizontal=True)

    fate_sel = fate[(fate["entity"] == sel_fate_region) & (fate["year"] >= 2000)].sort_values("year")
    fate_abs = fate_sel.set_index("year")[list(FATE_COLS.keys())]
    fate_abs.index = fate_abs.index.astype(str)

    if view_mode == "噸數":
        fate_chart = (fate_abs / 1e6).rename(columns=FATE_COLS)
        st.caption("堆疊面積 = 廢棄物去向；單位：百萬噸。")
        st.area_chart(fate_chart, y_label="百萬噸")
    else:
        row_total = fate_abs.sum(axis=1)
        fate_pct  = (fate_abs.div(row_total, axis=0) * 100).rename(columns=FATE_COLS)
        st.caption("堆疊面積 = 廢棄物去向佔比（%）；由同份資料各年加總換算。")
        st.area_chart(fate_pct, y_label="%")

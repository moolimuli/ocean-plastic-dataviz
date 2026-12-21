import streamlit as st
import pandas as pd
import plotly.express as px

if "countries" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

countries = st.session_state["countries"]

DISPLAY_NAME_OVERRIDE = {
    "TWN": "Taiwan",
    "HKG": "Hong Kong",
    "MAC": "Macao",
    "ESH": "Western Sahara",
}

display_df = countries.copy()
display_df["country_name"] = display_df.apply(
    lambda r: DISPLAY_NAME_OVERRIDE.get(r["Code"], r["country_name"]), axis=1
)

st.title("國家探索")

# ── 國家選擇 ──────────────────────────────────────────────────────────────
all_names  = sorted(display_df["country_name"].dropna().unique().tolist())
default_idx = next(
    (i for i, n in enumerate(all_names) if "taiwan" in n.lower()), 0
)
sel_country = st.selectbox("選擇國家", all_names, index=default_idx)

row = display_df[display_df["country_name"] == sel_country].iloc[0]
st.session_state["selected_country_code"] = row["Code"]

st.divider()

# ── 指標卡片 ──────────────────────────────────────────────────────────────
st.subheader("各項指標（2019 年）")

def fmt(val, unit="", decimals=2):
    if pd.isna(val):
        return "無資料"
    return f"{val:,.{decimals}f}{unit}"

def rank_label(rank_val):
    if pd.isna(rank_val):
        return None
    return f"全球第 {int(rank_val)} 名"

c1, c2, c3, c4 = st.columns(4)
c1.metric("入海塑膠量",     fmt(row["ocean_plastic_tonnes"], " 噸", 0),
          delta=rank_label(row["rank_ocean_plastic"]), delta_color="off")
c2.metric("佔全球入海量",   fmt(row["share_global_pct"], "%"),
          delta=rank_label(row["rank_share_global"]), delta_color="off")
c3.metric("人均管理不當量", fmt(row["mismanaged_per_capita_kg"], " kg"),
          delta=rank_label(row["rank_mismanaged_per_capita"]), delta_color="off")
c4.metric("入海機率",       fmt(row["ocean_probability_pct"], "%"),
          delta=rank_label(row["rank_ocean_probability"]), delta_color="off")

c5, c6 = st.columns(2)
pop_val = row.get("population_2019")
c5.metric("人口（2019）", fmt(pop_val, " 人", 0) if not pd.isna(pop_val) else "無資料")
quadrant_val = row.get("quadrant")
c6.metric("象限", quadrant_val if pd.notna(quadrant_val) else "無資料")

st.divider()

# ── 散點圖：這個國家在全球的位置 ──────────────────────────────────────────
st.subheader("這個國家在全球的位置")

quad_df = countries.dropna(
    subset=["mismanaged_per_capita_kg", "ocean_probability_pct", "quadrant"]
).copy()
quad_df["_size"] = quad_df["log_ocean_plastic"].fillna(0).clip(lower=2.0)

n_zero_prob = (quad_df["ocean_probability_pct"] == 0).sum()
quad_plot   = quad_df[quad_df["ocean_probability_pct"] > 0].copy()

med_x = quad_df["mismanaged_per_capita_kg"].median()
med_y = quad_df["ocean_probability_pct"].median()

sel_code = row["Code"]
sel_name = None
if sel_code in quad_plot["Code"].values:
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
st.caption(
    f"{zero_note}"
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
    height=560,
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

st.divider()

# ── 全球排行表 ────────────────────────────────────────────────────────────
st.subheader("全球排行表")

all_regions = sorted(countries["owid_region"].dropna().unique().tolist())
sel_region  = st.selectbox("洲別", ["全部"] + all_regions)
table_base  = countries if sel_region == "全部" else countries[countries["owid_region"] == sel_region]

rank_df = (
    table_base
    .merge(
        display_df[["Code","country_name"]].rename(columns={"country_name":"_display"}),
        on="Code", how="left",
    )
    .assign(country_name=lambda d: d["_display"].fillna(d["country_name"]))
    [[
        "country_name", "owid_region",
        "ocean_plastic_tonnes", "share_global_pct",
        "mismanaged_per_capita_kg", "ocean_probability_pct",
    ]]
    .rename(columns={
        "country_name":           "國家",
        "owid_region":            "洲別",
        "ocean_plastic_tonnes":   "入海量（噸）",
        "share_global_pct":       "全球佔比（%）",
        "mismanaged_per_capita_kg":"人均管理不當量（kg）",
        "ocean_probability_pct":  "入海機率（%）",
    })
    .sort_values("入海量（噸）", ascending=False)
    .reset_index(drop=True)
)

max_ocean = rank_df["入海量（噸）"].max()
max_share = rank_df["全球佔比（%）"].max()

st.dataframe(
    rank_df,
    width="stretch",
    height=600,
    column_config={
        "入海量（噸）": st.column_config.ProgressColumn(
            "入海量（噸）",
            min_value=0, max_value=max_ocean, format="%.0f",
        ),
        "全球佔比（%）": st.column_config.ProgressColumn(
            "全球佔比（%）",
            min_value=0, max_value=max_share, format="%.2f%%",
        ),
    },
)

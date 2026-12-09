import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

if "filtered" not in st.session_state:
    st.error("請用 streamlit run app.py 啟動")
    st.stop()

filtered  = st.session_state["filtered"]
countries = st.session_state["countries"]

GEO_TYPE_ZH = {
    "landlocked":         "內陸國",
    "island":             "島國",
    "continental_coastal":"大陸沿海國",
}

st.title("成因分析")

# ── H2 四象限散點圖 ───────────────────────────────────────────────────────
st.subheader("H2　管理失能 × 入海機率（四象限）")
st.caption(
    "切點：人均管理不當量中位數 & 入海機率中位數。"
    "右上象限「雙高」37 國合計佔全球入海量 58.3%，是最值得關注的污染來源。"
)

quad_df = (
    filtered
    .dropna(subset=["mismanaged_per_capita_kg","ocean_probability_pct","quadrant"])
    [["country_name","mismanaged_per_capita_kg","ocean_probability_pct",
      "log_ocean_plastic","quadrant"]]
    .rename(columns={
        "country_name":           "國家",
        "mismanaged_per_capita_kg":"人均管理不當量 (kg)",
        "ocean_probability_pct":  "入海機率 (%)",
        "log_ocean_plastic":      "log(入海塑膠量)",
        "quadrant":               "象限",
    })
)
st.scatter_chart(
    quad_df,
    x="人均管理不當量 (kg)",
    y="入海機率 (%)",
    size="log(入海塑膠量)",
    color="象限",
)

st.divider()

# ── 分布直方圖（log 轉換，放在 tabs）────────────────────────────────────
st.subheader("指標分布（log 轉換後）")
st.caption("分布極度偏斜，取 log1p 後才能看出各國的相對差距")

def draw_histogram(col_name, x_label):
    data = filtered[col_name].dropna()
    counts, bins = np.histogram(data, bins=20)
    bin_labels = [f"{b:.1f}" for b in bins[:-1]]
    st.bar_chart(pd.DataFrame({"國家數": counts}, index=bin_labels))

h_tab1, h_tab2 = st.tabs(["人均管理不當量", "入海塑膠量"])
with h_tab1:
    st.caption("x 軸：log1p(人均管理不當量 kg)")
    draw_histogram("log_mismanaged_per_capita", "log1p(人均管理不當量)")
with h_tab2:
    st.caption("x 軸：log1p(入海塑膠量 噸)")
    draw_histogram("log_ocean_plastic", "log1p(入海塑膠量)")

st.divider()

# ── H3 人均 GDP × 管理失能 ───────────────────────────────────────────────
st.subheader("H3　經濟發展 × 管理失能（倒 U 型假設）")
st.caption(
    "假設：中所得國家人均管理不當量最高（倒 U 型）。"
    "實際結果：低所得與中所得中位數接近（約 10–11 kg），高所得驟降至 0.5 kg 以下，"
    "呈現單調負相關（Spearman ρ = −0.56），假設不成立。"
)

gdp_left, gdp_right = st.columns(2)

with gdp_left:
    st.caption("散點圖：log(人均 GDP) × 人均管理不當量，顏色 = 洲別")
    gdp_df = (
        filtered
        .dropna(subset=["log_gdp_per_capita","mismanaged_per_capita_kg","owid_region"])
        [["country_name","log_gdp_per_capita","mismanaged_per_capita_kg","owid_region"]]
        .rename(columns={
            "country_name":           "國家",
            "log_gdp_per_capita":     "log(人均 GDP)",
            "mismanaged_per_capita_kg":"人均管理不當量 (kg)",
            "owid_region":            "洲別",
        })
    )
    st.scatter_chart(gdp_df, x="log(人均 GDP)", y="人均管理不當量 (kg)", color="洲別")

with gdp_right:
    st.caption("箱型圖：各洲人均管理不當量分布")
    box_gdp = filtered.dropna(subset=["owid_region","mismanaged_per_capita_kg"])
    fig = px.box(
        box_gdp, x="owid_region", y="mismanaged_per_capita_kg",
        color="owid_region",
        labels={
            "owid_region":            "洲別",
            "mismanaged_per_capita_kg":"人均管理不當量 (kg)",
        },
    )
    fig.update_layout(showlegend=False, xaxis_tickangle=-30)
    st.plotly_chart(fig, width="stretch")

st.divider()

# ── H5 海岸線密度 × 入海機率 ─────────────────────────────────────────────
st.subheader("H5　海岸線密度 × 入海機率")
st.caption(
    "海岸線長度與入海機率幾乎無相關（Spearman ρ = 0.007），"
    "海岸線／國土比則有中度正相關（ρ = 0.38）；島國入海機率中位數（3.5%）約為大陸沿海國（0.36%）的 10 倍。"
    "注意：入海機率本身已含地形因素，此處定位為「用直觀地理特徵拆解入海機率」，非完全獨立解釋。"
)

coast_left, coast_right = st.columns(2)

with coast_left:
    st.caption("散點圖：海岸線／國土比 × 入海機率，顏色 = 地理分類")
    coast_data = filtered.dropna(subset=["coast_to_area_ratio","ocean_probability_pct"]).copy()
    coast_data["地理分類"] = coast_data["geo_type"].map(GEO_TYPE_ZH)
    coast_df = (
        coast_data
        [["country_name","coast_to_area_ratio","ocean_probability_pct","地理分類"]]
        .rename(columns={
            "country_name":        "國家",
            "coast_to_area_ratio": "海岸線／國土比 (km/km²)",
            "ocean_probability_pct":"入海機率 (%)",
        })
    )
    st.scatter_chart(
        coast_df,
        x="海岸線／國土比 (km/km²)",
        y="入海機率 (%)",
        color="地理分類",
    )

with coast_right:
    st.caption("箱型圖：地理分類 × 入海機率")
    box_coast = filtered.dropna(subset=["ocean_probability_pct","geo_type"]).copy()
    box_coast["地理分類"] = box_coast["geo_type"].map(GEO_TYPE_ZH)
    fig2 = px.box(
        box_coast, x="地理分類", y="ocean_probability_pct",
        color="地理分類",
        labels={"ocean_probability_pct": "入海機率 (%)"},
        category_orders={"地理分類": ["內陸國","大陸沿海國","島國"]},
    )
    fig2.update_layout(showlegend=False)
    st.plotly_chart(fig2, width="stretch")

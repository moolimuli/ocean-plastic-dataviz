# 清洗報告 — 2026-12-14

## 1. 主資料（Meijer et al. 2021，2019 年）

  plastic-waste-emitted-to-the-ocean.csv
    2019 原始 171 筆 → 排除彙總列後 159 筆
  share-of-global-plastic-waste-emitted-to-the-ocean.csv
    2019 原始 170 筆 → 排除彙總列後 159 筆
  mismanaged-plastic-waste-per-capita.csv
    2019 原始 165 筆 → 排除彙總列後 159 筆
  probability-mismanaged-plastic-ocean.csv
    2019 原始 163 筆 → 排除彙總列後 163 筆

  合併後：163 個國家／地區

## 2. 人均 GDP（World Bank, 2019）＋洲別

  gdp-per-capita-worldbank.csv 2019：212 筆
  缺 GDP 的國家（12 個）：['ERI', 'ESH', 'GLP', 'GUF', 'MAF', 'MCO', 'MTQ', 'PRK', 'REU', 'TWN', 'VEN', 'YEM']
  合併 GDP 後：163 列

## 2b. 人口（OWID，2019 年）

  population.csv
    2019 原始 257 筆 → 排除彙總列後 243 筆
  population.csv 2019：243 筆（排除彙總列後）
  缺人口的國家（0 個）：[]
  合併人口後：163 列

## 2c. World Bank 所得分組（2019 年）

  world-bank-income-groups.csv 2019：218 筆
  缺所得分組的國家（4 個）：['ESH', 'GLP', 'MTQ', 'REU']
  各分組國家數：{'高所得': 59, '中高所得': 44, '中低所得': 39, '低所得': 17}
  合併所得分組後：163 列

## 3. 海岸線（CIA Factbook）

  coastlines.csv：235 列
  最終無法對應 ISO3（1 個）：['Netherlands Antilles']
  合併後缺海岸線（2 個）：['MAF', 'SXM']

## 4. 國家中心點座標（gavinr/world-countries-centroids）

  country-centroids.csv：249 列
  缺中心點（4 個）：['ESH', 'HKG', 'MAC', 'TWN']
  手動補座標（4 個）：['TWN', 'HKG', 'MAC', 'ESH']
  補座標後仍缺中心點（0 個）：[]

## 5. 地理分類與異常值標記

  地理分類：{'continental_coastal': 114, 'island': 44, 'landlocked': 5}
  入海量 = 0 的島國（14 個）：['COM', 'CPV', 'FSM', 'ISL', 'KIR', 'MAF', 'MDV', 'MHL', 'MLT', 'MUS', 'SXM', 'SYC', 'TON', 'WSM']
  入海量 = 0 的所有國家：26 個

## 6. 衍生欄位

  四象限中位數切點
    人均管理不當量：5.98 kg
    入海機率：       0.46%

  象限分布：
    高管理失能×低入海機率：42 國
    低管理失能×高入海機率：42 國
    低管理失能×低入海機率：38 國
    高管理失能×高入海機率：37 國

## 7. 輸出檔案

  countries_2019.csv：163 列 × 31 欄
  global_production.csv：69 列
  plastic_fate.csv：200 列

## 8. 缺值統計（countries_2019.csv）

  ocean_plastic_tonnes：4 筆缺值
  share_global_pct：4 筆缺值
  mismanaged_per_capita_kg：4 筆缺值
  gdp_per_capita_2015usd：12 筆缺值
  owid_region：12 筆缺值
  coastline_km：2 筆缺值


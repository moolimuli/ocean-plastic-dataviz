# ocean-plastic-dataviz

資料視覺化期末專題：全球海洋塑膠污染（SDG 14）Streamlit 儀表板

## 主題

海洋塑膠從哪來？管理失能、經濟發展，還是地理條件？

## 資料夾結構

```
data/raw/          原始下載檔，不手動修改（來源見 data/raw/SOURCES.md）
data/processed/    preprocess.py 的輸出，網站只讀這裡
preprocess.py      清洗與合併（階段 1）
app.py             Streamlit 入口（階段 2）
pages/             各分頁
docs/              清洗報告、決策紀錄
```

## 執行方式

```
pip install -r requirements.txt
python preprocess.py
streamlit run app.py
```

## 進度

- [x] 階段 0：建立 repo 骨架
- [ ] 階段 1：下載原始資料、前處理
- [ ] 階段 2：網站骨架
- [ ] 階段 3：圖表實作
- [ ] 階段 4：觀察與假設驗證
- [ ] 階段 5：簡報與 Q&A 準備

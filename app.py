import pandas as pd
import streamlit as st
from news.rss import fetch_news_for_watchlist
from utils.text import truncate
from ai.summarizer import has_openai_key, summarize_article

st.set_page_config(page_title="Stock Intelligence Hub", layout="wide")

st.title("📰 Stock Intelligence Hub v0.2")
st.caption("保有株ニュース取得 + OpenAI APIによるAI要約")

DEFAULT_WATCHLIST = """8035,東京エレクトロン,東京エレクトロン
8058,三菱商事,三菱商事
8316,三井住友FG,三井住友フィナンシャルグループ
IONQ,IonQ,IonQ
"""

if "news_df" not in st.session_state:
    st.session_state.news_df = pd.DataFrame()
if "summaries" not in st.session_state:
    st.session_state.summaries = {}


def parse_watchlist(text: str) -> list[dict]:
    items = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        code = parts[0] if len(parts) >= 1 else ""
        name = parts[1] if len(parts) >= 2 else code
        query = parts[2] if len(parts) >= 3 else name
        items.append({"code": code, "name": name, "query": query})
    return items


with st.sidebar:
    st.header("保有株・監視銘柄")
    st.write("形式：`コード,銘柄名,検索語`")
    watchlist_text = st.text_area("銘柄リスト", value=DEFAULT_WATCHLIST, height=180)
    days = st.slider("取得期間", 1, 30, 7)
    max_items = st.slider("1銘柄あたり最大ニュース数", 3, 30, 10)

    st.header("AI要約")
    use_ai = st.checkbox("AI要約を使う", value=False)
    model = st.selectbox("モデル", ["gpt-4.1-mini", "gpt-4o-mini"], index=0)
    max_summaries = st.slider("今回要約する最大件数", 1, 30, 10)

    run = st.button("📰 ニュース取得", type="primary")
    clear_cache = st.button("キャッシュクリア")

if clear_cache:
    st.cache_data.clear()
    st.session_state.summaries = {}
    st.success("キャッシュをクリアしました。")

watchlist = parse_watchlist(watchlist_text)

st.subheader("登録銘柄")
st.dataframe(pd.DataFrame(watchlist), use_container_width=True)

if use_ai and not has_openai_key():
    st.warning("AI要約を使うには、Streamlit CloudのSecretsに OPENAI_API_KEY を設定してください。")

if run:
    with st.spinner("ニュース取得中..."):
        st.session_state.news_df = fetch_news_for_watchlist(watchlist, days=days, max_items_per_stock=max_items)
    st.session_state.summaries = {}

news_df = st.session_state.news_df
st.subheader("関連ニュース")

if news_df.empty:
    st.info("左の条件を設定して「ニュース取得」を押してください。")
    st.stop()

col1, col2, col3 = st.columns(3)
col1.metric("取得ニュース数", len(news_df))
col2.metric("対象銘柄数", len(watchlist))
col3.metric("取得期間", f"{days}日")

stock_options = ["すべて"] + [f"{x['code']} {x['name']}" for x in watchlist]
selected_stock = st.selectbox("表示する銘柄", stock_options)

display_df = news_df.copy()
if selected_stock != "すべて":
    selected_code = selected_stock.split(" ")[0]
    display_df = display_df[display_df["code"] == selected_code]

csv = display_df.to_csv(index=False).encode("utf-8-sig")
st.download_button("CSVダウンロード", csv, "stock_news.csv", "text/csv")

if use_ai and has_openai_key():
    if st.button(f"🤖 表示中ニュースを最大{max_summaries}件AI要約"):
        target_rows = display_df.head(max_summaries)
        progress = st.progress(0)
        for i, (_, row) in enumerate(target_rows.iterrows(), start=1):
            key = f"{row.get('code','')}|{row.get('title','')}|{row.get('link','')}"
            if key not in st.session_state.summaries:
                with st.spinner(f"AI要約中 {i}/{len(target_rows)}"):
                    try:
                        st.session_state.summaries[key] = summarize_article(row.to_dict(), model=model)
                    except Exception as e:
                        st.session_state.summaries[key] = f"要約エラー：{type(e).__name__}: {e}"
            progress.progress(i / max(1, len(target_rows)))
        progress.empty()

for _, row in display_df.iterrows():
    key = f"{row.get('code','')}|{row.get('title','')}|{row.get('link','')}"
    with st.container(border=True):
        st.markdown(f"### {row.get('title', '')}")
        st.caption(f"{row.get('code', '')} {row.get('name', '')}｜{row.get('source', '')}｜{row.get('published', '')}")
        summary = row.get("summary", "")
        if summary:
            st.write(truncate(summary, 260))
        if key in st.session_state.summaries:
            st.markdown("#### 🤖 AI要約")
            st.write(st.session_state.summaries[key])
        link = row.get("link", "")
        cols = st.columns([1, 4])
        if link:
            cols[0].link_button("元記事を開く", link)
        if use_ai and has_openai_key():
            if cols[1].button("このニュースをAI要約", key=f"summarize_{key}"):
                with st.spinner("AI要約中..."):
                    try:
                        st.session_state.summaries[key] = summarize_article(row.to_dict(), model=model)
                        st.rerun()
                    except Exception as e:
                        st.error(f"要約エラー：{type(e).__name__}: {e}")

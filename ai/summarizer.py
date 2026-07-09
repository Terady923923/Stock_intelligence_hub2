import hashlib
import streamlit as st
from openai import OpenAI
from utils.text import build_summary_source

MODEL_DEFAULT = "gpt-4.1-mini"


def has_openai_key() -> bool:
    try:
        return bool(st.secrets.get("OPENAI_API_KEY"))
    except Exception:
        return False


def get_client() -> OpenAI:
    api_key = st.secrets.get("OPENAI_API_KEY")
    return OpenAI(api_key=api_key)


def make_article_id(row: dict) -> str:
    raw = f"{row.get('code','')}|{row.get('title','')}|{row.get('link','')}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


@st.cache_data(ttl=24 * 60 * 60, show_spinner=False)
def summarize_article_cached(article_id: str, title: str, source: str, published: str, summary: str, code: str, name: str, model: str = MODEL_DEFAULT) -> str:
    client = get_client()
    source_text = build_summary_source(title, source, published, summary, max_chars=1800)
    prompt = f"""
あなたは日本株ニュースを要約する投資リサーチ補助AIです。
以下のニュースを、保有株・監視銘柄「{code} {name}」との関係を意識して要約してください。

出力形式：
重要度：★1〜★5
3行要約：
・
・
・
株価材料：
ポジティブ / ネガティブ / 中立 / 不明
見るべきポイント：
・

注意：
- 売買を断定しない
- 投資助言ではなく、判断材料として述べる
- 元情報にないことを推測しすぎない
- 本文が不足する場合は「本文不足」と明記する

ニュース情報：
{source_text}
"""
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "あなたは日本株ニュースの要約と投資材料整理に特化したアシスタントです。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=450,
    )
    return resp.choices[0].message.content.strip()


def summarize_article(row: dict, model: str = MODEL_DEFAULT) -> str:
    article_id = make_article_id(row)
    return summarize_article_cached(
        article_id=article_id,
        title=row.get("title", ""),
        source=row.get("source", ""),
        published=row.get("published", ""),
        summary=row.get("summary", ""),
        code=row.get("code", ""),
        name=row.get("name", ""),
        model=model,
    )

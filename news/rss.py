from urllib.parse import quote_plus
from datetime import datetime, timezone
import feedparser
import pandas as pd
import streamlit as st
from dateutil import parser as date_parser
from utils.text import clean_html

GOOGLE_NEWS_RSS_BASE = "https://news.google.com/rss/search"


def build_google_news_url(query: str, days: int = 7, lang: str = "ja", country: str = "JP") -> str:
    q = f"{query} when:{days}d"
    return (
        f"{GOOGLE_NEWS_RSS_BASE}?q={quote_plus(q)}"
        f"&hl={lang}-{country}&gl={country}&ceid={country}:{lang}"
    )


def parse_datetime(entry):
    if getattr(entry, "published_parsed", None):
        try:
            return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        except Exception:
            pass
    published = getattr(entry, "published", None)
    if published:
        try:
            return date_parser.parse(published)
        except Exception:
            return None
    return None


@st.cache_data(ttl=20 * 60, show_spinner=False)
def fetch_google_news(query: str, days: int = 7, max_items: int = 10) -> list[dict]:
    url = build_google_news_url(query, days=days)
    feed = feedparser.parse(url)
    articles = []
    for entry in feed.entries[:max_items]:
        published_dt = parse_datetime(entry)
        source = ""
        try:
            source = entry.source.title
        except Exception:
            source = ""
        articles.append({
            "query": query,
            "title": getattr(entry, "title", ""),
            "source": source,
            "published": published_dt.isoformat() if published_dt else "",
            "summary": clean_html(getattr(entry, "summary", "")),
            "link": getattr(entry, "link", ""),
        })
    return articles


def fetch_news_for_watchlist(watchlist: list[dict], days: int = 7, max_items_per_stock: int = 10) -> pd.DataFrame:
    rows = []
    for item in watchlist:
        code = item.get("code", "")
        name = item.get("name", "")
        query = item.get("query") or name or code
        for a in fetch_google_news(query=query, days=days, max_items=max_items_per_stock):
            rows.append({
                "code": code,
                "name": name,
                "query": query,
                "title": a["title"],
                "source": a["source"],
                "published": a["published"],
                "summary": a["summary"],
                "link": a["link"],
            })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.drop_duplicates(subset=["title", "link"]).reset_index(drop=True)
    df["_published_dt"] = pd.to_datetime(df["published"], errors="coerce")
    df = df.sort_values("_published_dt", ascending=False).drop(columns=["_published_dt"]).reset_index(drop=True)
    return df

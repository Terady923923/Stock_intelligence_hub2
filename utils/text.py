import re
from bs4 import BeautifulSoup


def clean_html(text: str) -> str:
    if not text:
        return ""
    soup = BeautifulSoup(text, "html.parser")
    cleaned = soup.get_text(" ", strip=True)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def truncate(text: str, max_len: int = 220) -> str:
    if not text:
        return ""
    return text if len(text) <= max_len else text[:max_len] + "..."


def build_summary_source(title: str, source: str, published: str, summary: str, max_chars: int = 1800) -> str:
    text = f"タイトル: {title}\n配信元: {source}\n日時: {published}\n概要: {summary}"
    return truncate(text, max_chars)

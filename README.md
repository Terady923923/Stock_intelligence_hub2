# Stock Intelligence Hub v0.2

## 機能
- Google News RSSから保有株・監視銘柄ニュース取得
- 元記事リンク表示
- CSVダウンロード
- OpenAI APIを使ったAI要約
- 要約件数を制限してAPI料金を抑制

## Streamlit Cloud Secrets
Streamlit Cloudの app settings > Secrets に以下を入れてください。

```toml
OPENAI_API_KEY = "sk-..."
```

APIキーはGitHubに絶対にアップロードしないでください。

## Main file path
`app.py`

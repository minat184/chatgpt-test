# web_collect

`web_collect.py` は、指定URLから辿れる Web リソース（`href` / `src` / `srcset`）を収集し、JSONで表示するCLIです。

## 使い方

```bash
python3 web_collect.py https://example.com
```

外部ドメインを含める場合:

```bash
python3 web_collect.py https://example.com --allow-external
```

## 主なオプション

- `--max-pages`: クロール最大ページ数（既定: 30）
- `--timeout`: HTTPタイムアウト秒（既定: 10）
- `--allow-external`: 外部ドメインも収集

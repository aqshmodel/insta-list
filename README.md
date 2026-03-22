# Insta List Generator

Google Maps の店舗データと Instagram アカウントを自動で紐付け、営業リストを Google スプレッドシートに出力するツールです。

## 概要

キーワード（例：「盛岡 居酒屋」）を入力すると、以下の処理を自動で実行します。

1. **Google Maps Text Search** で店舗情報（店名・住所・評価・電話番号・Webサイト等）を取得
2. **Google Custom Search** で各店舗の Instagram プロフィール URL を3段階検索で特定
3. **Instagram Graph API (Business Discovery)** でフォロワー数・投稿数・最終投稿日を取得
4. 結果を **Google スプレッドシート**（A〜P列・16項目）に自動書き込み

## 機能

| 機能 | 説明 |
|---|---|
| 🔍 キーワード検索 | 地域 + 業種で店舗を一括検索 |
| 📸 Instagram 特定 | 3段階検索ロジックでアカウントを自動特定 |
| 📊 IG メトリクス取得 | フォロワー数・投稿数・最終投稿日を取得 |
| 📋 スプレッドシート出力 | 16列の営業リストを自動生成 |
| 🔄 一括更新 | 過去リストの Instagram 情報を後から一括取得 |
| 🔐 パスワード認証 | Web UI にアクセス制限 |
| 📡 ジョブキュー | 複数キーワードを順次処理 |

## 出力カラム（A〜P列）

| 列 | 内容 |
|---|---|
| A | 店名 |
| B | Instagram URL |
| C | アカウント名 |
| D | フォロワー数 |
| E | 投稿数 |
| F | 最終投稿日 |
| G | 口コミ評価 |
| H | 口コミ件数 |
| I | 電話番号 |
| J | Web サイト |
| K | 都道府県 |
| L | 市区町村 |
| M | 住所 |
| N | 営業時間 |
| O | 情報源 |
| P | Places ID（重複排除用） |

## ファイル構成

```
.
├── index.html              # Web UI（パスワード認証 + 検索フォーム）
├── main.py                 # メイン処理（検索 → IG特定 → スプレッドシート書き込み）
├── update_insta_metrics.py # 過去リストの Instagram 情報一括更新
├── request.py              # CGI: キーワード受付 → ジョブ登録
├── auth.py                 # CGI: パスワード認証 API
├── status.py               # CGI: ジョブキュー & ログ表示
├── trigger_update.py       # CGI: IG一括取得のバックグラウンド起動
├── run.sh                  # cron 用実行スクリプト
├── credentials.json        # Google サービスアカウント認証（※Git管理外）
├── .env                    # 環境変数（※Git管理外）
└── .gitignore
```

## セットアップ

### 1. 必要な環境

- Python 3.x
- 共有サーバー上の CGI 実行環境（CGI スクリプトとして動作）

### 2. Python パッケージのインストール

```bash
pip install requests python-dotenv google-auth google-api-python-client
```

### 3. 環境変数の設定

プロジェクトルートに `.env` ファイルを作成してください。

```env
GOOGLE_MAPS_API_KEY=your_google_maps_api_key
SEARCH_ENGINE_ID=your_custom_search_engine_id
SPREADSHEET_ID=your_spreadsheet_id
WEB_PASSWORD=your_web_password
INSTAGRAM_ACCESS_TOKEN=your_instagram_access_token
INSTAGRAM_BUSINESS_ID=your_instagram_business_id
```

### 4. Google サービスアカウント

`credentials.json` を取得してプロジェクトルートに配置してください。スプレッドシートへの書き込み権限が必要です。

### 5. cron 設定（自動実行）

```cron
*/5 * * * * /path/to/run.sh
```

5分ごとにジョブキューを確認し、未処理のキーワードがあれば順次実行します。

## 使い方

1. Web UI（`index.html`）にアクセスし、パスワードで認証
2. キーワード（例：「盛岡 居酒屋」）を入力して「リスト作成を予約する」をクリック
3. 処理状況は「処理状況を確認する」から確認
4. 完了後、スプレッドシートで結果を確認

## 利用 API

- [Google Maps Places API](https://developers.google.com/maps/documentation/places/web-service)（Text Search / Place Details）
- [Google Custom Search API](https://developers.google.com/custom-search/v1/overview)
- [Instagram Graph API](https://developers.google.com/instagram)（Business Discovery）
- [Google Sheets API](https://developers.google.com/sheets/api)

## ライセンス

Private - 社内利用限定

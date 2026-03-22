#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import cgi
import os
import sys
import cgitb
from dotenv import load_dotenv

# エラーをブラウザに表示させる（デバッグ用）
cgitb.enable()

# ==========================================
# 設定・環境変数の読み込み
# ==========================================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# .envファイルを読み込む
load_dotenv(os.path.join(CURRENT_DIR, '.env'))

# 環境変数からパスワードとジョブファイルのパスを取得
SAVED_PASSWORD = os.getenv('WEB_PASSWORD')
JOB_FILE = os.path.join(CURRENT_DIR, 'jobs.txt')

# --- CORS対策ここから ---
print("Access-Control-Allow-Origin: https://insta-list.aqsh.co.jp")
print("Access-Control-Allow-Methods: POST, GET, OPTIONS")
# --- CORS対策ここまで ---

# HTMLヘッダーの出力
print("Content-Type: text/html; charset=utf-8\n")

# フォームデータの受け取り
form = cgi.FieldStorage()
keyword = form.getvalue('keyword')
input_password = form.getvalue('web_password')

# ==========================================
# HTMLテンプレート（成功時・エラー時共通）
# ==========================================
def print_html(title, message, is_error=False):
    bg_color = "#fff5f5" if is_error else "#f4f7f6"
    text_color = "#d9534f" if is_error else "#333"
    
    html = f"""
    <!DOCTYPE html>
    <html lang="ja">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <style>
            body {{ font-family: -apple-system, sans-serif; background-color: {bg_color}; padding: 40px 20px; text-align: center; color: #333; }}
            .card {{ background: white; max-width: 400px; margin: 0 auto; padding: 30px; border-radius: 12px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }}
            h2 {{ color: {text_color}; margin-top: 0; }}
            p {{ line-height: 1.6; color: #666; }}
            .btn {{ display: inline-block; margin-top: 20px; padding: 10px 20px; background: #333; color: white; text-decoration: none; border-radius: 5px; font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="card">
            <h2>{title}</h2>
            <p>{message}</p>
            <a href="https://insta-list.aqsh.co.jp/" class="btn">検索画面へ戻る</a>
        </div>
    </body>
    </html>
    """
    print(html)

# ==========================================
# メインロジック
# ==========================================

# 1. パスワードチェック
if not input_password or input_password != SAVED_PASSWORD:
    print_html(
        "認証エラー", 
        "パスワードが正しくないか、セッションが切れています。もう一度トップページからやり直してください。", 
        is_error=True
    )
    sys.exit()

# 2. キーワードの有無チェック
if not keyword:
    print_html(
        "入力エラー", 
        "キーワードが空です。検索したい地域や業種を入力してください。", 
        is_error=True
    )
    sys.exit()

# 3. ジョブ登録処理
try:
    # 追記モードでキーワードを保存
    with open(JOB_FILE, 'a', encoding='utf-8') as f:
        f.write(keyword.strip() + '\n')
    
    print_html(
        "✅ 予約完了", 
        f"キーワード「<strong>{keyword}</strong>」をリスト作成待ちに追加しました。<br>数分以内に処理が開始されます。"
    )

except Exception as e:
    print_html(
        "システムエラー", 
        f"ファイルの書き込みに失敗しました。サーバーの権限設定を確認してください。<br>({e})", 
        is_error=True
    )
#!/usr/local/bin/python3
# -*- coding: utf-8 -*-
"""
CGIラッパー: update_insta_metrics.py をバックグラウンドで起動するエンドポイント。
UIのボタンから呼び出される。
"""

import cgi
import json
import os
import subprocess
import sys
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))
SAVED_PASSWORD = os.getenv('WEB_PASSWORD')

# --- CORS対策 ---
print("Access-Control-Allow-Origin: https://insta-list.aqsh.co.jp")
print("Access-Control-Allow-Methods: POST, GET, OPTIONS")
print("Access-Control-Allow-Headers: Content-Type")

if os.environ.get('REQUEST_METHOD') == 'OPTIONS':
    print("Content-Type: text/plain\n")
    sys.exit(0)

print("Content-Type: application/json; charset=utf-8\n")

# パスワードチェック
form = cgi.FieldStorage()
input_password = form.getvalue('password')

if not input_password or input_password != SAVED_PASSWORD:
    print(json.dumps({"status": "error", "message": "認証エラー"}))
    sys.exit(0)

# バックグラウンドでスクリプトを起動
script_path = os.path.join(BASE_DIR, 'update_insta_metrics.py')
try:
    subprocess.Popen(
        ['/usr/local/bin/python3', script_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=BASE_DIR
    )
    print(json.dumps({"status": "success", "message": "Instagram情報の一括取得を開始しました。処理状況はログで確認できます。"}))
except Exception as e:
    print(json.dumps({"status": "error", "message": f"起動エラー: {e}"}))

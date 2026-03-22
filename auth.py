#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import cgi
import json
import os
from dotenv import load_dotenv

# 設定読み込み
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))
SAVED_PASSWORD = os.getenv('WEB_PASSWORD')

# --- CORS対策ここから ---
# 許可する送信元（あなたのサブドメイン）を指定します
print("Access-Control-Allow-Origin: https://insta-list.aqsh.co.jp")
print("Access-Control-Allow-Methods: POST, GET, OPTIONS")
print("Access-Control-Allow-Headers: Content-Type")
# --- CORS対策ここまで ---

print("Content-Type: application/json; charset=utf-8\n")

form = cgi.FieldStorage()
input_password = form.getvalue('password')

# 判定
if input_password == SAVED_PASSWORD:
    print(json.dumps({"status": "success"}))
else:
    print(json.dumps({"status": "error", "message": "パスワードが正しくありません"}))
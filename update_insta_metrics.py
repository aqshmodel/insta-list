#!/usr/local/bin/python3
# -*- coding: utf-8 -*-
"""
過去リストに対してInstagram Graph API (Business Discovery) を一括実行し、
C〜F列（アカウント名・フォロワー数・投稿数・最終投稿日）を埋めるスクリプト。

使い方: python3 update_insta_metrics.py
"""

import os
import time
import datetime
import traceback
import requests
import fcntl
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

# ==========================================
# 設定
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, 'process_log.txt')
LOCK_FILE = os.path.join(BASE_DIR, 'ig_update.lock')  # main.pyとは別のロック
JSON_FILE = os.path.join(BASE_DIR, 'credentials.json')

try:
    load_dotenv(os.path.join(BASE_DIR, '.env'))
except: pass

SPREADSHEET_ID = os.getenv('SPREADSHEET_ID')
INSTAGRAM_ACCESS_TOKEN = os.getenv('INSTAGRAM_ACCESS_TOKEN')
INSTAGRAM_BUSINESS_ID = os.getenv('INSTAGRAM_BUSINESS_ID')
SHEET_NAME = 'シート1'

def log(message):
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {message}\n")
    except: pass

def get_service():
    creds = Credentials.from_service_account_file(JSON_FILE, scopes=['https://www.googleapis.com/auth/spreadsheets'])
    return build('sheets', 'v4', credentials=creds)

def extract_username_from_url(insta_url):
    if not insta_url: return None
    try:
        path = insta_url.lower().split('instagram.com/')[-1].split('?')[0].strip('/')
        if path and '/' not in path:
            return path
    except: pass
    return None

def fetch_insta_metrics(username):
    if not username or not INSTAGRAM_ACCESS_TOKEN or not INSTAGRAM_BUSINESS_ID:
        return '', '', '', ''
    
    url = f"https://graph.facebook.com/v19.0/{INSTAGRAM_BUSINESS_ID}"
    params = {
        'fields': f'business_discovery.username({username}){{name,followers_count,media_count,media.limit(1){{timestamp}}}}',
        'access_token': INSTAGRAM_ACCESS_TOKEN
    }
    try:
        time.sleep(20)
        res = requests.get(url, params=params)
        
        # レート制限に達した場合は待機して1回だけリトライ
        if res.status_code == 429:
            log(f"    [IG] Rate limit hit. Waiting 60s...")
            time.sleep(60)
            res = requests.get(url, params=params)
        
        data = res.json()
        
        if 'error' in data:
            log(f"    [IG] {username}: {data['error'].get('message', 'Unknown error')}")
            return '', '', '', ''
        
        bd = data.get('business_discovery', {})
        name = bd.get('name', '')
        followers = bd.get('followers_count', '')
        media_count = bd.get('media_count', '')
        
        last_post_date = ''
        media_data = bd.get('media', {}).get('data', [])
        if media_data:
            raw_ts = media_data[0].get('timestamp', '')
            if raw_ts:
                last_post_date = raw_ts[:10]
        
        log(f"    [IG] {username}: followers={followers}, posts={media_count}, last={last_post_date}")
        return name, followers, media_count, last_post_date
    except Exception as e:
        log(f"    [!] Instagram API Error: {e}")
    return '', '', '', ''

def main():
    # 排他制御（main.pyと同じロックファイルを使用）
    lock_file = open(LOCK_FILE, 'w')
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except IOError:
        log("[IG-UPDATE] Another process is running. Skipped.")
        return

    log("=== [IG-UPDATE] START: 過去リストのInstagram情報一括取得 ===")
    
    service = get_service()
    
    # スプレッドシートの全行を読み込む（A〜F列）
    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=f"{SHEET_NAME}!A:F"
    ).execute()
    rows = result.get('values', [])
    
    if not rows:
        log("[IG-UPDATE] No data found in spreadsheet.")
        lock_file.close()
        return
    
    updated_count = 0
    skipped_count = 0
    error_count = 0
    
    for i, row in enumerate(rows):
        # ヘッダー行（1行目）はスキップ
        if i == 0:
            continue
        
        # B列（Instagram URL）が存在するか確認
        insta_url = row[1] if len(row) > 1 else ''
        if not insta_url:
            continue
        
        # C列（アカウント名）が空の行のみ処理する
        ig_name = row[2] if len(row) > 2 else ''
        if ig_name:
            skipped_count += 1
            continue
        
        # ユーザー名を抽出
        username = extract_username_from_url(insta_url)
        if not username:
            continue
        
        log(f"  [IG-UPDATE] Row {i+1}: {username}")
        name, followers, media_count, last_post = fetch_insta_metrics(username)
        
        if not name and not followers:
            error_count += 1
            continue
        
        # C〜F列を更新（行番号は1-indexed、i+1がシート上の行番号）
        row_num = i + 1
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=f"{SHEET_NAME}!C{row_num}:F{row_num}",
            valueInputOption='USER_ENTERED',
            body={'values': [[name, followers, media_count, last_post]]}
        ).execute()
        
        updated_count += 1
        log(f"  [IG-UPDATE] Row {i+1}: Updated ✓")
    
    log(f"=== [IG-UPDATE] COMPLETED: {updated_count} updated, {skipped_count} skipped (already filled), {error_count} errors ===")
    lock_file.close()

if __name__ == '__main__':
    try:
        main()
    except:
        log(traceback.format_exc())

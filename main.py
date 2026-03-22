#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import sys
import os
import time
import re
import datetime
import traceback
import requests
import unicodedata
import fcntl
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

# ==========================================
# 設定・ログ
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, 'process_log.txt')
LOCK_FILE = os.path.join(BASE_DIR, 'process.lock')

def log(message):
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {message}\n")
    except: pass

def rotate_log_file(max_lines=2000, keep_lines=1000):
    if not os.path.exists(LOG_FILE): return
    try:
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        if len(lines) > max_lines:
            with open(LOG_FILE, 'w', encoding='utf-8') as f:
                f.writelines(lines[-keep_lines:])
            log(f"[System] Log rotated. ({len(lines)} -> {keep_lines} lines)")
    except: pass

try:
    load_dotenv()
except: pass

API_KEY = os.getenv('GOOGLE_MAPS_API_KEY')
SEARCH_ENGINE_ID = os.getenv('SEARCH_ENGINE_ID')
SPREADSHEET_ID = os.getenv('SPREADSHEET_ID')
INSTAGRAM_ACCESS_TOKEN = os.getenv('INSTAGRAM_ACCESS_TOKEN')
INSTAGRAM_BUSINESS_ID = os.getenv('INSTAGRAM_BUSINESS_ID')
JSON_FILE = os.path.join(BASE_DIR, 'credentials.json')
JOB_FILE = os.path.join(BASE_DIR, 'jobs.txt')
SHEET_NAME = 'シート1'

# ==========================================
# Instagram 判定・クレンジングロジック
# ==========================================

def is_profile_url(url):
    u = url.lower()
    if 'instagram.com/' not in u: return False
    ng_list = ['/p/', '/reel/', '/reels/', '/tv/', '/explore/', '/locations/', '/tags/', '/ar/', '/stories/', 'sharer']
    if any(ng in u for ng in ng_list): return False
    try:
        path_part = u.split('instagram.com/')[-1].split('?')[0].strip('/')
        if not path_part or '/' in path_part or path_part in ['about', 'legal', 'terms', 'explore', 'reels', 'developer', 'directory']:
            return False
    except: return False
    return True

def clean_store_name_for_query(name):
    if not name: return ""
    name = re.sub(r'【.*?】', ' ', name)
    name = re.sub(r'（.*?）', ' ', name)
    name = re.sub(r'\(.*?\)', ' ', name)
    name = re.sub(r'\[.*?\]', ' ', name)
    name = re.sub(r'[！？!？＆&：:／/｜|＿+,、。」「]', ' ', name)
    return ' '.join(name.split())

def extract_industry_keywords(search_keyword):
    """
    検索ワードから地名以外をすべて抽出する（3語検索対応）
    例：「エステ 脱毛 盛岡市」 -> 「エステ 脱毛」
    """
    parts = search_keyword.split()
    # 地名（県、市、区、町、村）を含まないワードをすべて結合
    industry_parts = [p for p in parts if not any(x in p for x in ['都','道','府','県','市','区','町','村'])]
    if industry_parts:
        return " ".join(industry_parts)
    return search_keyword # 地名しかない場合は全部返す

# ==========================================
# 詳細情報 (Contact Data) 取得ロジック
# ==========================================

def fetch_place_details(place_id):
    url = "https://maps.googleapis.com/maps/api/place/details/json"
    params = {
        'key': API_KEY,
        'place_id': place_id,
        'language': 'ja',
        'fields': 'formatted_phone_number,website,opening_hours'
    }
    try:
        time.sleep(0.5)
        res = requests.get(url, params=params)
        data = res.json().get('result', {})
        
        phone = data.get('formatted_phone_number', '')
        website = data.get('website', '')
        opening_hours = ''
        if 'opening_hours' in data and 'weekday_text' in data['opening_hours']:
            opening_hours = " / ".join(data['opening_hours']['weekday_text'])
            
        return phone, website, opening_hours
    except Exception as e:
        log(f"    [!] Place Details API Error: {e}")
    return '', '', ''

# ==========================================
# Instagram Graph API (Business Discovery)
# ==========================================

def extract_username_from_url(insta_url):
    """Instagram URLからユーザー名を抽出する"""
    if not insta_url: return None
    try:
        path = insta_url.lower().split('instagram.com/')[-1].split('?')[0].strip('/')
        if path and '/' not in path:
            return path
    except: pass
    return None

def fetch_insta_metrics(username):
    """
    Business Discovery APIでフォロワー数・投稿数・最終投稿日を取得する。
    返り値: (アカウント名, フォロワー数, 投稿数, 最終投稿日)
    """
    if not username or not INSTAGRAM_ACCESS_TOKEN or not INSTAGRAM_BUSINESS_ID:
        return '', '', '', ''
    
    url = f"https://graph.facebook.com/v19.0/{INSTAGRAM_BUSINESS_ID}"
    params = {
        'fields': f'business_discovery.username({username}){{name,followers_count,media_count,media.limit(1){{timestamp}}}}',
        'access_token': INSTAGRAM_ACCESS_TOKEN
    }
    try:
        time.sleep(3)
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
        
        # 最終投稿日の取得
        last_post_date = ''
        media_data = bd.get('media', {}).get('data', [])
        if media_data:
            raw_ts = media_data[0].get('timestamp', '')
            if raw_ts:
                # ISO 8601 → YYYY-MM-DD 形式に変換
                last_post_date = raw_ts[:10]
        
        log(f"    [IG] {username}: followers={followers}, posts={media_count}, last={last_post_date}")
        return name, followers, media_count, last_post_date
    except Exception as e:
        log(f"    [!] Instagram API Error: {e}")
    return '', '', '', ''

# ==========================================
# 3段階検索ロジック
# ==========================================

def fetch_first_profile(query):
    url = "https://www.googleapis.com/customsearch/v1"
    params = {'key': API_KEY, 'cx': SEARCH_ENGINE_ID, 'q': query, 'num': 10}
    try:
        time.sleep(1.2)
        res = requests.get(url, params=params)
        data = res.json()
        if 'items' not in data: return None
        for i, item in enumerate(data['items']):
            link = item['link']
            if is_profile_url(link):
                return link.split('?')[0].rstrip('/') + '/'
    except Exception as e:
        log(f"    [!] Google API Error: {e}")
    return None

def find_insta_from_search(store_name, user_keyword):
    clean_name = clean_store_name_for_query(store_name)
    if not clean_name: return None
    industry_query = extract_industry_keywords(user_keyword)

    # Tier 1: 店名 + ユーザーワードそのまま
    q1 = f"{clean_name} {user_keyword} instagram"
    log(f"  [Search 1] {q1}")
    res = fetch_first_profile(q1)
    if res: return res
    
    # Tier 2: 店名 + ドメイン指定
    q2 = f'{clean_name} "instagram.com"'
    log(f"  [Search 2] {q2}")
    res = fetch_first_profile(q2)
    if res: return res
    
    # Tier 3: 店名 + 地名以外のワードすべて（全国検索）
    q3 = f"{clean_name} {industry_query} instagram"
    log(f"  [Search 3] {q3}")
    res = fetch_first_profile(q3)
    if res: return res
    
    return None

# ==========================================
# Google 共通処理
# ==========================================

def get_service():
    creds = Credentials.from_service_account_file(JSON_FILE, scopes=['https://www.googleapis.com/auth/spreadsheets'])
    return build('sheets', 'v4', credentials=creds)

def parse_address(full_address):
    if not full_address: return "", "", ""
    addr = full_address.replace("日本、", "").strip()
    addr = re.sub(r'〒\d{3}-\d{4}\s*', '', addr)
    pattern = r'(.{2,3}?[都道府県])((?:.+?郡.+?[町村]|.+?市.+?区|.+?[市区町村]))(.+)'
    match = re.search(pattern, addr)
    if match: return match.group(1).strip(), match.group(2).strip(), match.group(3).strip()
    return "", "", addr

def append_to_sheet(service, data_list):
    if not data_list: return
    service.spreadsheets().values().append(
        spreadsheetId=SPREADSHEET_ID, range=f"{SHEET_NAME}!A:P",
        valueInputOption='USER_ENTERED', body={'values': data_list}
    ).execute()

def get_existing_ids(service):
    try:
        res = service.spreadsheets().values().get(spreadsheetId=SPREADSHEET_ID, range=f"{SHEET_NAME}!P:P").execute()
        return set([r[0] for r in res.get('values', []) if r])
    except: return set()

# ==========================================
# 実行コア
# ==========================================

def execute_search(keyword, location=None, radius=None, existing_ids=None, service=None):
    base_url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    params = {'query': keyword, 'key': API_KEY, 'language': 'ja'}
    if location:
        params['location'] = location
        params['radius'] = radius

    page_token = None
    all_added_count = 0
    total_found_in_session = 0
    first_loc = None

    while True:
        if page_token:
            params['pagetoken'] = page_token
            time.sleep(2)

        data = requests.get(base_url, params=params).json()
        results = data.get('results', [])
        total_found_in_session += len(results)
        
        rows = []
        for p in results:
            if not first_loc: first_loc = p.get('geometry', {}).get('location')
            pid = p.get('place_id')
            if pid in existing_ids: continue
            existing_ids.add(pid)
            
            pref, city, other = parse_address(p.get('formatted_address', ''))
            name = p.get('name')
            insta = find_insta_from_search(name, keyword)
            phone, website, opening_hours = fetch_place_details(pid)
            
            # Instagram Graph API でフォロワー数等を取得
            ig_name, followers, media_count, last_post = '', '', '', ''
            if insta:
                username = extract_username_from_url(insta)
                if username:
                    ig_name, followers, media_count, last_post = fetch_insta_metrics(username)
            
            # A〜P列（16列）の順序で格納
            rows.append([
                name,                                      # A: 店名
                insta or "",                                # B: Instagram URL
                ig_name,                                   # C: アカウント名
                followers,                                 # D: フォロワー数
                media_count,                               # E: 投稿数
                last_post,                                 # F: 最終投稿日
                p.get('rating', ''),                       # G: 口コミ評価
                p.get('user_ratings_total', ''),            # H: 口コミ件数
                phone,                                     # I: 電話番号
                website,                                   # J: Webサイト
                pref,                                      # K: 都道府県
                city,                                      # L: 市区町村
                other,                                     # M: 住所
                opening_hours,                             # N: 営業時間
                "GoogleSearch" if insta else "",            # O: 情報源
                pid                                        # P: Places ID
            ])
        
        if rows:
            append_to_sheet(service, rows)
            all_added_count += len(rows)
            log(f"  [Write] {len(rows)} rows added.")

        page_token = data.get('next_page_token')
        if not page_token: break
    
    return all_added_count, total_found_in_session, first_loc

def main():
    lock_file = open(LOCK_FILE, 'w')
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except IOError: return

    rotate_log_file(2000, 1000)

    if not os.path.exists(JOB_FILE): return
    with open(JOB_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    if not lines: return
    
    target = lines[0].strip()
    with open(JOB_FILE, 'w', encoding='utf-8') as f:
        f.writelines(lines[1:])

    log(f"=== [3-TIER-FINAL-V2] START: {target} ===")
    service = get_service()
    existing_ids = get_existing_ids(service)

    added, found, loc = execute_search(target, existing_ids=existing_ids, service=service)

    if found >= 20 and loc:
        log("Checking neighbors (8 directions)...")
        d = 0.02
        dirs = [(d,0),(-d,0),(0,d),(0,-d),(d,d),(d,-d),(-d,d),(-d,-d)]
        for lat_off, lng_off in dirs:
            execute_search(target, location=f"{loc['lat']+lat_off},{loc['lng']+lng_off}", radius=2000, existing_ids=existing_ids, service=service)

    log(f"=== PROCESS COMPLETED: {target} ===")
    lock_file.close()

if __name__ == '__main__':
    try: main()
    except: log(traceback.format_exc())
#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import cgi
import os
import html
import datetime

print("Content-Type: text/html; charset=utf-8\n")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(CURRENT_DIR, 'process_log.txt')
JOB_FILE = os.path.join(CURRENT_DIR, 'jobs.txt')

def read_file_lines(filepath):
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f.readlines() if line.strip()]
    except:
        return []

def read_log_reverse(filepath, lines_count=100):
    if not os.path.exists(filepath):
        return ["(ログファイルがまだありません)"]
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        # 最新のログを上に表示するため逆順にする
        return list(reversed(lines[-lines_count:]))
    except Exception as e:
        return [f"ログ読み込みエラー: {e}"]

# データ取得
jobs = read_file_lines(JOB_FILE)
raw_logs = read_log_reverse(LOG_FILE)

# ログのHTMLエスケープ処理（安全対策）
safe_logs = []
for line in raw_logs:
    safe_line = html.escape(line) # <script>などが埋め込まれても無害化
    safe_logs.append(safe_line)
log_content = "".join(safe_logs)

# 待機ジョブのHTML生成
jobs_html = ""
if jobs:
    for job in jobs:
        safe_job = html.escape(job)
        jobs_html += f'<div class="job-item"><span class="badge">待機中</span> <span class="job-text">{safe_job}</span></div>'
else:
    jobs_html = '<div class="empty-state">現在、待機中のキーワードはありません<br><span style="font-size:11px">新しい検索は検索画面から追加してください</span></div>'

# 最終更新時刻
now_str = datetime.datetime.now().strftime('%H:%M:%S')

# HTML出力
print(f"""
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
    <title>処理ステータス | Aqsh Tool</title>
    <style>
        :root {{
            --primary-color: #333;
            --accent-color: #007bff;
            --bg-color: #f4f7f6;
            --card-bg: #ffffff;
            --text-color: #333;
            --border-radius: 12px;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            margin: 0;
            padding: 20px;
            max-width: 600px;
            margin: 0 auto;
        }}

        h1 {{
            font-size: 18px;
            text-align: center;
            margin-bottom: 20px;
            color: #555;
            font-weight: 800;
            letter-spacing: 0.05em;
        }}

        .card {{
            background: var(--card-bg);
            border-radius: var(--border-radius);
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
            padding: 0; /* Padding moved to inner elements */
            margin-bottom: 20px;
            overflow: hidden;
            border: 1px solid rgba(0,0,0,0.02);
        }}

        .card-header {{
            background: #fafafa;
            font-size: 13px;
            font-weight: 700;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 1px;
            padding: 15px 20px;
            border-bottom: 1px solid #eee;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .card-body {{
            padding: 0;
        }}

        /* ジョブリストのデザイン */
        .job-item {{
            display: flex;
            align-items: center;
            padding: 15px 20px;
            border-bottom: 1px solid #f5f5f5;
            background: #fff;
            transition: background 0.2s;
        }}
        .job-item:last-child {{ border-bottom: none; }}
        
        .badge {{
            background: #e3f2fd;
            color: #1565c0;
            font-size: 10px;
            padding: 4px 8px;
            border-radius: 12px;
            margin-right: 12px;
            font-weight: 700;
            flex-shrink: 0;
            text-transform: uppercase;
        }}
        .job-text {{
            font-size: 15px;
            font-weight: 600;
            color: #333;
        }}
        .empty-state {{
            text-align: center;
            color: #999;
            font-size: 14px;
            padding: 40px 20px;
            background: #fcfcfc;
        }}

        /* ログエリアのデザイン */
        .log-container {{
            background: #1e1e1e;
            color: #f1f1f1;
            padding: 15px;
            font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
            font-size: 11px;
            line-height: 1.6;
            height: 320px;
            overflow-y: scroll;
            white-space: pre-wrap; /* 折り返し */
            word-break: break-all;
            -webkit-overflow-scrolling: touch;
            border-top: 1px solid #333;
        }}
        /* エラーログを目立たせる */
        .log-container:contains("ERROR") {{
            color: #ff6b6b;
        }}

        /* ボタン類 */
        .btn-group {{
            display: flex;
            gap: 12px;
            margin-top: 30px;
        }}
        
        .btn {{
            flex: 1;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 14px;
            border-radius: 10px;
            text-decoration: none;
            font-weight: 700;
            font-size: 14px;
            transition: all 0.2s;
            cursor: pointer;
            border: none;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }}
        
        .btn-refresh {{ 
            background: var(--accent-color); 
            color: #fff; 
        }}
        .btn-back {{ 
            background: #fff; 
            color: #555; 
            border: 1px solid #eee;
        }}
        
        .btn:active {{ transform: translateY(1px); box-shadow: none; }}

        .update-info {{
            font-size: 11px;
            color: #bbb;
            text-align: center;
            margin-top: 15px;
            font-family: monospace;
        }}

    </style>
    <script>
        // キャッシュを回避してリロードする関数
        function reloadPage() {{
            var url = window.location.href.split('?')[0];
            var timestamp = new Date().getTime();
            window.location.href = url + '?t=' + timestamp;
        }}

        // 10秒ごとに自動更新
        setTimeout(reloadPage, 10000);
    </script>
</head>
<body>

    <h1>SYSTEM STATUS</h1>

    <div class="card">
        <div class="card-header">
            Job Queue
            <span style="font-size:10px; color:#999; font-weight:normal;">{len(jobs)} WAITING</span>
        </div>
        <div class="card-body">
            {jobs_html}
        </div>
    </div>

    <div class="card">
        <div class="card-header">Process Log (Latest 100 lines)</div>
        <div class="log-container">
{log_content}
        </div>
    </div>

    <div class="btn-group">
        <a href="https://insta-list.aqsh.co.jp/" class="btn btn-back">← 検索画面へ戻る</a>
        <button onclick="reloadPage()" class="btn btn-refresh">最新の状態に更新</button>
    </div>
    
    <div class="update-info">Last Updated: {now_str}</div>

</body>
</html>
""")
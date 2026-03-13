import json
import os
import re
import uuid
import hashlib
import base64
from datetime import datetime
from PIL import Image, ImageOps
from google import genai
import streamlit as st

# 🌟 雲端與本地雙棲金鑰讀取法
try:
    from api_keys import GEMINI_API_KEY
except ImportError:
    # 如果找不到本地檔案，就去讀取 Streamlit 雲端的安全金鑰
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

from pokemon_dict import get_series_name

client = genai.Client(api_key=GEMINI_API_KEY)

DIRS = ["card_images", "avatars", "post_media"]
for d in DIRS:
    if not os.path.exists(d): os.makedirs(d)

DB_USERS = "users.json"
DB_POSTS = "posts.json"
DB_REQUESTS = "friend_requests.json"
DB_MESSAGES = "messages.json"

# ================= 資料庫通用操作 =================
def db_read(file, default_type):
    if os.path.exists(file):
        try:
            with open(file, "r", encoding="utf-8") as f: return json.load(f)
        except: pass
    return default_type

def db_write(file, data):
    with open(file, "w", encoding="utf-8") as f: json.dump(data, f, indent=4, ensure_ascii=False)

# ================= 使用者與權限管理 =================
def hash_password(password): return hashlib.sha256(password.encode()).hexdigest()

def get_user_data(username):
    users = db_read(DB_USERS, {})
    for uid, info in users.items():
        if info['username'] == username: return info, uid
    return None, None

def get_avatar(username):
    users = db_read(DB_USERS, {})
    for uid, info in users.items():
        if info['username'] == username and info.get('avatar'):
            if os.path.exists(info['avatar']): return info['avatar']
            if info['avatar'].startswith("http"): return info['avatar']
    return f"https://api.dicebear.com/7.x/pixel-art/svg?seed={username}"

def login_user(login_id, login_pwd):
    users = db_read(DB_USERS, {})
    hashed_pwd = hash_password(login_pwd)
    for uid, info in users.items():
        if (info['email'] == login_id or info['username'] == login_id) and info['password'] == hashed_pwd:
            return info['username']
    return None

def register_user(email, username, pwd, pwd_confirm):
    users = db_read(DB_USERS, {})
    if not bool(re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email)): return False, "⚠️ 電子郵件格式錯誤"
    if not username: return False, "⚠️ 請輸入使用者名稱"
    if not bool(re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[A-Za-z\d]{8,12}$', pwd)): return False, "⚠️ 密碼不符規定(8-12位，含大小寫英數字)"
    if pwd != pwd_confirm: return False, "⚠️ 兩次密碼輸入不一致"
    if any(u['email'] == email for u in users.values()): return False, "⚠️ Email 已註冊"
    if any(u['username'] == username for u in users.values()): return False, "⚠️ 名稱已被使用"
    
    users[str(uuid.uuid4())] = {
        "email": email, "username": username, "password": hash_password(pwd),
        "avatar": "", "friends": [], "blocked": []
    }
    db_write(DB_USERS, users)
    return True, "✅ 註冊成功！請切換到「登入」標籤。"

def get_notifications(username):
    requests = db_read(DB_REQUESTS, [])
    messages = db_read(DB_MESSAGES, [])
    req_count = sum(1 for r in requests if r['receiver'] == username)
    msg_count = sum(1 for m in messages if m['receiver'] == username and not m.get('is_read', False))
    return req_count, msg_count

def mark_messages_read(receiver, sender):
    messages = db_read(DB_MESSAGES, [])
    changed = False
    for m in messages:
        if m['receiver'] == receiver and m['sender'] == sender and not m.get('is_read', False):
            m['is_read'] = True
            changed = True
    if changed: db_write(DB_MESSAGES, messages)

# ================= AI 辨識系統 =================
def scan_card(img_file):
    img = Image.open(img_file)
    if img.mode in ("RGBA", "P"): img = img.convert("RGB")
    ext = "jpg" if img.mode == "RGB" and img_file.name.endswith(".png") else img_file.name.split('.')[-1]
    img_filename = f"card_{uuid.uuid4().hex[:8]}.{ext}"
    img_path = os.path.join("card_images", img_filename)
    
    # 🌟 包含生成背景故事的進階 prompt
    prompt = """請分析這張寶可夢卡片並回傳JSON：{"name":"名稱","card_id":"卡號","series_code":"左下角代碼","rarity":"稀有度","description":"請用繁體中文簡短介紹這張卡片的寶可夢背景故事、招式特色或在卡牌遊戲中的戰術亮點(約50字)"}"""
    try:
        response = client.models.generate_content(model="gemini-3-flash-preview", contents=[prompt, img])
        match = re.search(r'\{.*\}', response.text, re.DOTALL)
        if match:
            new_card = json.loads(match.group(0))
            img.save(img_path)
            new_card['local_img'] = img_path
            raw_code = new_card.pop('series_code', 'UNKNOWN')
            full_name, correct_code = get_series_name(raw_code)
            new_card['series_id'] = correct_code
            new_card['series_full'] = full_name
            return True, new_card
        return False, "格式錯誤"
    except Exception as e: return False, str(e)

# ================= 全站資料庫檢索系統 =================
def search_all_collections(query):
    results = []
    query = str(query).lower()
    users = db_read(DB_USERS, {})

    for file in os.listdir("."):
        if file.startswith("collection_") and file.endswith(".json"):
            username = file.replace("collection_", "").replace(".json", "")
            if not any(u['username'] == username for u in users.values()): continue

            data = db_read(file, [])
            for card in data:
                if (query in card.get('name', '').lower() or 
                    query in card.get('card_id', '').lower() or 
                    query in card.get('series_full', '').lower()):
                    results.append({
                        "owner": username,
                        "card": card
                    })
    return results

# ================= 🛡️ 系統後台專用功能 =================
def get_system_stats():
    users = db_read(DB_USERS, {})
    posts = db_read(DB_POSTS, [])
    total_cards = sum(sum(c.get('owned_count', 1) for c in db_read(f, [])) for f in os.listdir(".") if f.startswith("collection_") and f.endswith(".json"))
    return len(users), len(posts), total_cards

def get_all_users(): return db_read(DB_USERS, {})
def get_all_posts(): return db_read(DB_POSTS, [])
def delete_user_admin(target_username):
    users = db_read(DB_USERS, {})
    target_uid = next((uid for uid, info in users.items() if info['username'] == target_username), None)
    if target_uid:
        del users[target_uid]; db_write(DB_USERS, users)
        if os.path.exists(f"collection_{target_username}.json"): os.remove(f"collection_{target_username}.json")
        return True
    return False
def delete_post_admin(post_id):
    db_write(DB_POSTS, [p for p in db_read(DB_POSTS, []) if p['id'] != post_id])
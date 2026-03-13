import streamlit as st
import time
import os
import uuid
import base64
from datetime import datetime
from PIL import Image

# 🌟 匯入我們的後台核心引擎
import backend_core as backend

st.set_page_config(page_title="卡牌轉生所 V16.1", layout="wide", page_icon="🃏")

# ================= 🎨 UI 優化黑科技 =================
st.markdown("""
<style>
    /* 🌟 引入 Google Fonts 圓黑字型 (Zen Maru Gothic) */
    @import url('https://fonts.googleapis.com/css2?family=Zen+Maru+Gothic:wght@900&display=swap');

    /* 🌟 側邊欄專屬 Logo 設定 */
    .sidebar-logo {
        font-family: 'Zen Maru Gothic', 'Microsoft JhengHei', sans-serif;
        font-size: 36px;
        font-weight: 900;
        color: var(--text-color);
        text-align: center;
        margin-bottom: 25px;
        margin-top: 15px;
        letter-spacing: 3px;
    }

    /* 放大全站基礎字體 */
    html, body, p, span, button, input, textarea, div[data-baseweb="select"] { font-size: 18px !important; }
    h1 { font-size: 2.5rem !important; }
    h2 { font-size: 2rem !important; }
    h3 { font-size: 1.5rem !important; }
    
    /* 隱藏側邊欄單選圓圈 */
    [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radio"] { display: none !important; }
    [data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child { display: none !important; }
    
    /* 側邊欄文字樣式與動畫 */
    [data-testid="stSidebar"] [data-testid="stRadio"] label p {
        font-size: 22px !important; font-weight: bold !important; padding: 10px 0px; cursor: pointer; transition: color 0.2s ease-in-out;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label p:hover { color: #FF4B4B !important; }
    
    /* 將最後一個選項推到左下角 */
    [data-testid="stSidebar"] div[role="radiogroup"] { min-height: 55vh; display: flex; flex-direction: column; }
    [data-testid="stSidebar"] div[role="radiogroup"] > label:last-child {
        margin-top: auto !important; border-top: 1px solid #ddd; padding-top: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ================= 網址 Cookie 記憶與狀態 =================
if 'logged_in' not in st.session_state: st.session_state.logged_in = False
if 'current_user' not in st.session_state: st.session_state.current_user = None
if 'view_target' not in st.session_state: st.session_state.view_target = None
if 'search_friend_result' not in st.session_state: st.session_state.search_friend_result = None
if 'active_chat' not in st.session_state: st.session_state.active_chat = None

# 免重登檢查
if not st.session_state.logged_in and "auto_login" in st.query_params:
    saved_user = st.query_params["auto_login"]
    if backend.get_user_data(saved_user)[0]:
        st.session_state.logged_in = True
        st.session_state.current_user = saved_user

# 攔截點擊頭像傳來的網址參數
if "view_target" in st.query_params:
    target = st.query_params["view_target"]
    del st.query_params["view_target"]
    if st.session_state.logged_in:
        st.session_state.view_target = target
        st.rerun()

def render_clickable_avatar(username, width=60):
    avatar_path = backend.get_avatar(username)
    if avatar_path.startswith("http"): img_src = avatar_path
    else:
        try:
            with open(avatar_path, "rb") as f: img_src = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode()}"
        except: img_src = f"https://api.dicebear.com/7.x/pixel-art/svg?seed={username}"

    current_user = st.session_state.get('current_user', '')
    href = f"?auto_login={current_user}&view_target={username}" if current_user else f"?view_target={username}"
    html = f'<a href="{href}" target="_self"><img src="{img_src}" width="{width}" height="{width}" style="border-radius: 12px; object-fit: cover; cursor: pointer; border: 2px solid #ddd; transition: transform 0.2s;" onmouseover="this.style.transform=\'scale(1.05)\'" onmouseout="this.style.transform=\'scale(1)\'"></a>'
    st.markdown(html, unsafe_allow_html=True)

# ================= 介面：登入與註冊 (已修復 Key 衝突) =================
def login_register_screen():
    st.title("🛡️ 卡牌轉生所 - 訓練家登入")
    tab1, tab2 = st.tabs(["🔑 登入", "📝 註冊帳號"])
    
    with tab1:
        login_id = st.text_input("電子郵件 或 使用者名稱", key="login_id")
        login_pwd = st.text_input("密碼", type="password", key="login_pwd")
        if st.button("登入", use_container_width=True):
            user = backend.login_user(login_id, login_pwd)
            if user:
                st.session_state.logged_in, st.session_state.current_user = True, user
                st.query_params["auto_login"] = user; st.rerun()
            else: st.error("❌ 帳號或密碼錯誤！")
            
    with tab2:
        reg_email = st.text_input("電子郵件", key="reg_email")
        reg_username = st.text_input("使用者名稱", max_chars=16, key="reg_username")
        c1, c2 = st.columns(2)
        with c1:
            reg_pwd = st.text_input("密碼", type="password", key="reg_pwd")
        with c2:
            reg_pwd_confirm = st.text_input("確認密碼", type="password", key="reg_pwd_confirm")
            
        if st.button("註冊", use_container_width=True):
            success, msg = backend.register_user(reg_email, reg_username, reg_pwd, reg_pwd_confirm)
            if success: st.success(msg)
            else: st.error(msg)

# ================= 介面：各分頁功能 =================
def page_my_collection():
    st.title("🃏 我的卡冊與掃描")
    user_db = f"collection_{st.session_state.current_user}.json"
    
    with st.expander("📸 展開 AI 批量掃描器", expanded=False):
        uploaded_files = st.file_uploader("選擇多張照片...", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
        if uploaded_files and st.button("🚀 開始批量辨識"):
            progress_bar, status_text = st.progress(0), st.empty()
            current_data = backend.db_read(user_db, [])
            for i, file in enumerate(uploaded_files):
                status_text.text(f"處理中 ({i+1}/{len(uploaded_files)})...")
                success, result = backend.scan_card(file)
                if success:
                    new_card = result
                    found = False
                    for card in current_data:
                        if card['card_id'] == new_card['card_id'] and card.get('series_id') == new_card['series_id']:
                            card['owned_count'] = card.get('owned_count', 0) + 1
                            card['local_img'] = new_card['local_img']
                            found = True; break
                    if not found:
                        new_card.update({"owned_count": 1, "on_sale": False, "is_favorite": False})
                        current_data.append(new_card)
                progress_bar.progress((i + 1) / len(uploaded_files)); time.sleep(1)
            backend.db_write(user_db, current_data); st.rerun()

    data = backend.db_read(user_db, [])
    if not data: st.info("卡冊目前空空如也，快去掃描吧！")
    else:
        series_groups = {}
        for idx, card in enumerate(data):
            key = f"{card.get('series_full', '未知')} ({card.get('series_id', '?')})"
            if key not in series_groups: series_groups[key] = []
            series_groups[key].append({"idx": idx, "card": card})

        for group, items in sorted(series_groups.items()):
            with st.expander(f"✨ {group} ｜ 解鎖 {len(items)} 種 ｜ 擁有 {sum(i['card'].get('owned_count',1) for i in items)} 張"):
                cols = st.columns(4)
                for i, item in enumerate(items):
                    orig_idx, card = item['idx'], item['card']
                    with cols[i % 4]:
                        with st.container(border=True):
                            if card.get('local_img') and os.path.exists(card['local_img']): st.image(card['local_img'], use_container_width=True)
                            st.markdown(f"**{card['name']}**")
                            st.caption(f"`{card['card_id']}` | **{card['rarity']}**")
                            
                            new_qty = st.number_input("數量", 0, value=card.get('owned_count',1), key=f"q_{orig_idx}")
                            if new_qty == 0:
                                if st.button("🗑️ 刪除", key=f"d_{orig_idx}"): data.pop(orig_idx); backend.db_write(user_db, data); st.rerun()
                            elif new_qty != card.get('owned_count',1):
                                data[orig_idx]['owned_count'] = new_qty; backend.db_write(user_db, data); st.rerun()
                            
                            if new_qty > 0:
                                cA, cB = st.columns(2)
                                with cA:
                                    old_s = card.get('on_sale', False)
                                    new_s = st.toggle("販售", old_s, key=f"t_{orig_idx}")
                                    if new_s != old_s: data[orig_idx]['on_sale'] = new_s; backend.db_write(user_db, data); st.rerun()
                                with cB:
                                    old_f = card.get('is_favorite', False)
                                    new_f = st.toggle("⭐ 最愛", old_f, key=f"fav_{orig_idx}")
                                    if new_f != old_f: data[orig_idx]['is_favorite'] = new_f; backend.db_write(user_db, data); st.rerun()

def page_search_cards():
    st.title("🔍 全站卡牌檢索中心")
    tab1, tab2 = st.tabs(["🔤 文字關鍵字搜尋", "📸 AI 圖片辨識搜尋"])

    with tab1:
        st.write("透過卡片名稱、卡號 (如 `034/071`) 或系列名稱，搜尋全站玩家的收藏庫！")
        query = st.text_input("輸入關鍵字 (例如：皮卡丘、SAR)...")
        if st.button("搜尋資料庫", type="primary") and query:
            results = backend.search_all_collections(query)
            if not results:
                st.warning("全站目前沒有人擁有符合條件的卡片。")
            else:
                st.success(f"🎉 找到 {len(results)} 筆相符的收藏紀錄！")
                cols = st.columns(4)
                for idx, res in enumerate(results):
                    with cols[idx % 4]:
                        with st.container(border=True):
                            card = res['card']
                            owner = res['owner']
                            if card.get('local_img') and os.path.exists(card['local_img']):
                                st.image(card['local_img'])
                            st.markdown(f"**{card['name']}**")
                            st.caption(f"{card.get('card_id')} | {card.get('rarity')}")
                            
                            st.divider()
                            c1, c2 = st.columns([1, 3])
                            with c1: render_clickable_avatar(owner, width=35)
                            with c2: st.write(f"擁有: **{card.get('owned_count', 1)}** 張")

    with tab2:
        st.write("不知道卡名？上傳照片讓 AI 幫你辨識，產生專屬圖鑑情報，並秒搜誰擁有這張卡！")
        uploaded_file = st.file_uploader("上傳卡片照片...", type=["jpg", "png", "jpeg"])
        if uploaded_file and st.button("🚀 開始辨識並尋找"):
            with st.spinner("🤖 AI 正在解析卡片並查閱圖鑑資料庫..."):
                success, result = backend.scan_card(uploaded_file)
                if success:
                    st.success("✅ 辨識成功！")
                    
                    with st.container(border=True):
                        colA, colB = st.columns([2, 5])
                        with colA: 
                            st.image(result.get('local_img'))
                        with colB:
                            st.markdown(f"## {result.get('name')}")
                            st.markdown(f"**卡號:** `{result.get('card_id')}` | **稀有度:** `{result.get('rarity')}`")
                            st.markdown(f"**所屬系列:** {result.get('series_full')} ({result.get('series_id')})")
                            st.divider()
                            st.info(f"📜 **卡牌圖鑑情報**\n\n{result.get('description', '這是一張極具潛力的神秘寶可夢卡牌！')}")
                    
                    st.subheader("🕵️‍♂️ 持有者追蹤雷達")
                    owners = backend.search_all_collections(result.get('card_id'))
                    if not owners:
                        st.warning("目前全站還沒有任何人登錄過這張卡喔，這可能是張稀有卡！快去「我的卡冊」把它收編吧！")
                    else:
                        st.write(f"在全站找到了 **{len(owners)}** 位擁有此卡的訓練家：")
                        for o in owners:
                            with st.container():
                                c1, c2, c3 = st.columns([1, 8, 2])
                                with c1: render_clickable_avatar(o['owner'], width=40)
                                with c2: st.markdown(f"**{o['owner']}** 擁有 **{o['card'].get('owned_count', 1)}** 張")
                                with c3:
                                    if o['card'].get('on_sale'): st.error("🔥 待售中")
                else:
                    st.error(f"❌ 辨識失敗: {result}")

def page_community():
    st.title("🌐 卡牌轉生所社群")
    posts = backend.db_read(backend.DB_POSTS, [])
    me = st.session_state.current_user
    search_query = st.text_input("🔍 搜尋貼文內容或發文者...")
    
    with st.container(border=True):
        st.subheader("✍️ 分享卡牌或尋找交易")
        post_content = st.text_area("寫些什麼...", placeholder="我剛剛抽到了夢幻！")
        post_media = st.file_uploader("🖼️ 附加圖片或影片 (選填)", type=["jpg", "png", "mp4"])
        
        if st.button("發布貼文", type="primary") and (post_content or post_media):
            media_path = ""
            if post_media:
                ext = post_media.name.split('.')[-1]
                media_path = os.path.join("post_media", f"media_{uuid.uuid4().hex[:8]}.{ext}")
                with open(media_path, "wb") as f: f.write(post_media.getbuffer())
            posts.insert(0, {
                "id": str(uuid.uuid4()), "author": me, "content": post_content, "media_path": media_path,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "likes": [], "comments": []
            })
            backend.db_write(backend.DB_POSTS, posts); st.rerun()
            
    st.divider()
    display_posts = [p for p in posts if not search_query or search_query.lower() in p['content'].lower() or search_query.lower() in p['author'].lower()]

    for p_idx, post in enumerate(display_posts):
        with st.container(border=True):
            col1, col2 = st.columns([1, 15])
            with col1: render_clickable_avatar(post['author'], width=60)
            with col2:
                header_c1, header_c2 = st.columns([8, 2])
                with header_c1: st.markdown(f"### {post['author']}")
                with header_c2:
                    if post['author'] == me or me == "admin":
                        if st.button("🗑️ 刪文", key=f"del_p_{post['id']}"):
                            posts = [p for p in posts if p['id'] != post['id']]; backend.db_write(backend.DB_POSTS, posts); st.rerun()
                            
                st.caption(post['timestamp'])
                st.write(post['content'])
                
                if post.get('media_path') and os.path.exists(post['media_path']):
                    if post['media_path'].endswith('.mp4'): st.video(post['media_path'])
                    else: st.image(post['media_path'], width=300)
                
                c1, c2 = st.columns([2, 8])
                has_liked = me in post['likes']
                like_btn = "❤️ 收回讚" if has_liked else "🤍 按讚"
                if c1.button(f"{like_btn} ({len(post['likes'])})", key=f"like_{post['id']}"):
                    if has_liked: post['likes'].remove(me)
                    else: post['likes'].append(me)
                    backend.db_write(backend.DB_POSTS, posts); st.rerun()
                    
                with st.expander(f"💬 留言 ({len(post['comments'])})"):
                    for cmt_idx, cmt in enumerate(post['comments']):
                        cc1, cc2, cc3 = st.columns([1, 8, 1])
                        with cc1: render_clickable_avatar(cmt['author'], width=35)
                        with cc2: st.markdown(f"**{cmt['author']}**: {cmt['content']}")
                        with cc3:
                            if cmt['author'] == me or me == "admin":
                                if st.button("❌", key=f"del_c_{post['id']}_{cmt_idx}"):
                                    post['comments'].pop(cmt_idx); backend.db_write(backend.DB_POSTS, posts); st.rerun()
                                    
                    new_cmt = st.text_input("新增留言...", key=f"cmt_in_{post['id']}")
                    if st.button("送出", key=f"cmt_btn_{post['id']}") and new_cmt:
                        post['comments'].append({"author": me, "content": new_cmt})
                        backend.db_write(backend.DB_POSTS, posts); st.rerun()

def page_friends():
    st.title("👥 訓練家通訊錄")
    cur_user_data, me_uid = backend.get_user_data(st.session_state.current_user)
    friends = cur_user_data.get('friends', [])
    requests = backend.db_read(backend.DB_REQUESTS, [])
    messages = backend.db_read(backend.DB_MESSAGES, [])
    
    tab1, tab2, tab3, tab4 = st.tabs(["👥 好友列表", "💬 聊天室", "➕ 新增好友", "🔔 交友邀請"])
    
    with tab1:
        if not friends: st.info("你目前還沒有好友。")
        else:
            cols = st.columns(5)
            for idx, f_name in enumerate(friends):
                with cols[idx % 5]:
                    with st.container(border=True):
                        render_clickable_avatar(f_name, width=100)
                        st.markdown(f"<div style='text-align:center'><b>{f_name}</b></div>", unsafe_allow_html=True)
                        if st.button("💔 刪除", key=f"f_del_{f_name}", use_container_width=True):
                            all_users = backend.db_read(backend.DB_USERS, {})
                            t_data, t_uid = backend.get_user_data(f_name)
                            all_users[me_uid]['friends'].remove(f_name)
                            if st.session_state.current_user in all_users[t_uid]['friends']:
                                all_users[t_uid]['friends'].remove(st.session_state.current_user)
                            backend.db_write(backend.DB_USERS, all_users); st.rerun()

    with tab2:
        if not friends: st.info("新增好友後即可開始聊天！")
        else:
            c1, c2 = st.columns([3, 7])
            with c1:
                st.write("**📱 選擇對話**")
                for f_name in friends:
                    unread_count = sum(1 for m in messages if m['sender'] == f_name and m['receiver'] == st.session_state.current_user and not m.get('is_read', False))
                    badge = f" 🔴({unread_count})" if unread_count > 0 else ""
                    btn_type = "primary" if st.session_state.active_chat == f_name else "secondary"
                    if st.button(f"💬 {f_name}{badge}", key=f"chat_select_{f_name}", use_container_width=True, type=btn_type):
                        st.session_state.active_chat = f_name
                        st.rerun()
                        
            with c2:
                selected_friend = st.session_state.active_chat
                if selected_friend and selected_friend in friends:
                    backend.mark_messages_read(st.session_state.current_user, selected_friend)
                    messages = backend.db_read(backend.DB_MESSAGES, [])
                    
                    header_c1, header_c2 = st.columns([8,2])
                    with header_c1: st.subheader(f"與 {selected_friend} 的對話")
                    with header_c2: 
                        if st.button("🔄 刷新", use_container_width=True): st.rerun()
                        
                    with st.container(height=400, border=True):
                        for msg in messages:
                            if (msg['sender'] == st.session_state.current_user and msg['receiver'] == selected_friend) or \
                               (msg['sender'] == selected_friend and msg['receiver'] == st.session_state.current_user):
                                with st.chat_message("user" if msg['sender'] == st.session_state.current_user else "assistant", avatar=backend.get_avatar(msg['sender'])):
                                    st.write(msg['content'])
                                    st.caption(msg['timestamp'])
                    
                    new_msg = st.chat_input(f"傳送訊息給 {selected_friend}...")
                    if new_msg:
                        messages.append({
                            "id": str(uuid.uuid4()), "sender": st.session_state.current_user,
                            "receiver": selected_friend, "content": new_msg, "timestamp": datetime.now().strftime("%m/%d %H:%M:%S"),
                            "is_read": False 
                        })
                        backend.db_write(backend.DB_MESSAGES, messages); st.rerun()
                else: st.info("👈 請從左側點擊好友名稱開始對話。")

    with tab3:
        st.subheader("🔍 搜尋並新增好友")
        search_input = st.text_input("輸入完整的訓練家名稱：")
        if st.button("尋找"): st.session_state.search_friend_result = search_input
        if st.session_state.search_friend_result:
            target_user = st.session_state.search_friend_result
            target_data, target_uid = backend.get_user_data(target_user)
            if not target_data: st.error("找不到該訓練家！")
            elif target_user == st.session_state.current_user: st.warning("這是你自己的帳號！")
            elif target_user in friends: st.info("你們已經是好友了！")
            elif st.session_state.current_user in target_data.get('blocked', []): st.error("🚫 你無法加此人為好友。")
            else:
                st.divider()
                colA, colB = st.columns([1, 4])
                with colA: render_clickable_avatar(target_user, width=100)
                with colB:
                    st.markdown(f"### {target_user}")
                    reason = st.text_input("打個招呼吧：", value="你好，我想加你好友！")
                    if st.button("發送邀請", type="primary"):
                        reqs = backend.db_read(backend.DB_REQUESTS, [])
                        if any(r['sender'] == st.session_state.current_user and r['receiver'] == target_user for r in reqs):
                            st.warning("你已送出過邀請，請耐心等待。")
                        else:
                            reqs.append({"id": str(uuid.uuid4()), "sender": st.session_state.current_user, "receiver": target_user, "reason": reason})
                            backend.db_write(backend.DB_REQUESTS, reqs)
                            st.session_state.search_friend_result = None 
                            st.success("✅ 邀請已送出！"); time.sleep(1); st.rerun()

    with tab4:
        my_reqs = [r for r in requests if r['receiver'] == st.session_state.current_user]
        if not my_reqs: st.info("目前沒有新的交友邀請。")
        for req in my_reqs:
            with st.container(border=True):
                colA, colB = st.columns([1, 10])
                with colA: render_clickable_avatar(req['sender'], width=60)
                with colB:
                    st.markdown(f"📩 來自 **{req['sender']}** 的邀請")
                    st.write(f"💬 留言：{req['reason']}")
                    c_acc, c_rej, c_blk = st.columns(3)
                    if c_acc.button("✅ 同意", key=f"acc_{req['id']}"):
                        all_users = backend.db_read(backend.DB_USERS, {})
                        sender_data, sender_uid = backend.get_user_data(req['sender'])
                        all_users[me_uid].setdefault('friends', []).append(req['sender'])
                        all_users[sender_uid].setdefault('friends', []).append(st.session_state.current_user)
                        backend.db_write(backend.DB_USERS, all_users)
                        backend.db_write(backend.DB_REQUESTS, [r for r in requests if r['id'] != req['id']]); st.rerun()
                    if c_rej.button("❌ 拒絕", key=f"rej_{req['id']}"):
                        backend.db_write(backend.DB_REQUESTS, [r for r in requests if r['id'] != req['id']]); st.rerun()
                    if c_blk.button("🚫 封鎖", key=f"blk_{req['id']}"):
                        all_users = backend.db_read(backend.DB_USERS, {})
                        all_users[me_uid].setdefault('blocked', []).append(req['sender'])
                        backend.db_write(backend.DB_USERS, all_users)
                        backend.db_write(backend.DB_REQUESTS, [r for r in requests if r['id'] != req['id']]); st.rerun()

def page_settings():
    st.title("⚙️ 個人資料與設定")
    all_users = backend.db_read(backend.DB_USERS, {})
    me_uid = next(uid for uid, info in all_users.items() if info['username'] == st.session_state.current_user)
    me = st.session_state.current_user
    
    st.subheader("目前頭像")
    st.image(backend.get_avatar(me), width=150)
    st.divider()
    
    st.write("👉 **上傳自訂頭像並裁切**")
    new_avatar = st.file_uploader("選擇圖片", type=['jpg','png','jpeg'])
    
    if new_avatar:
        img = Image.open(new_avatar)
        if img.mode in ("RGBA", "P"): img = img.convert("RGB")
        w, h = img.size
        
        col1, col2 = st.columns([1, 1])
        with col1:
            zoom = st.slider("🔍 放大倍率", 1.0, 3.0, 1.0, 0.1)
            max_offset_x = int(w / 2) if w > 100 else 100
            max_offset_y = int(h / 2) if h > 100 else 100
            offset_x = st.slider("↔️ 左右移動", -max_offset_x, max_offset_x, 0)
            offset_y = st.slider("↕️ 上下移動", -max_offset_y, max_offset_y, 0)
            
            if st.button("💾 確認並更新頭像", type="primary"):
                box_size = min(w, h) / zoom
                left, top = (w - box_size) / 2 + offset_x, (h - box_size) / 2 + offset_y
                right, bottom = left + box_size, top + box_size
                cropped_img = img.crop((left, top, right, bottom)).resize((256, 256), Image.Resampling.LANCZOS)
                avatar_path = os.path.join("avatars", f"av_{me}.jpg")
                cropped_img.save(avatar_path)
                
                all_users[me_uid]['avatar'] = avatar_path
                backend.db_write(backend.DB_USERS, all_users); st.success("頭像已更新！"); time.sleep(1); st.rerun()
                
        with col2:
            st.write("👁️ **預覽裁切結果**")
            box_size = min(w, h) / zoom
            left, top = (w - box_size) / 2 + offset_x, (h - box_size) / 2 + offset_y
            right, bottom = left + box_size, top + box_size
            preview_img = img.crop((left, top, right, bottom)).resize((256, 256), Image.Resampling.LANCZOS)
            st.image(preview_img, width=200)

def page_view_user(target_user):
    if st.button("⬅️ 返回上一頁"):
        st.session_state.view_target = None
        st.rerun()
        
    target_data, _ = backend.get_user_data(target_user)
    if not target_data: st.error("找不到該使用者！"); return
        
    if st.session_state.current_user in target_data.get('blocked', []):
        st.error(f"🚫 你無法查看 {target_user} 的資料，因為你已被對方封鎖。"); return
        
    col1, col2 = st.columns([1, 8])
    with col1: st.image(backend.get_avatar(target_user), width=100)
    with col2: st.title(f"{target_user} 的主頁")
    
    cur_user_data, _ = backend.get_user_data(st.session_state.current_user)
    if target_user == st.session_state.current_user: st.info("這是你自己的主頁。")
    elif target_user in cur_user_data.get('friends', []): st.success("✅ 你們已經是好友了！")
    else:
        with st.expander("➕ 送出交友邀請"):
            reason = st.text_input("打個招呼吧：", value="你好，我想加你好友！", key="profile_req")
            if st.button("送出邀請", key="profile_req_btn"):
                reqs = backend.db_read(backend.DB_REQUESTS, [])
                if any(r['sender'] == st.session_state.current_user and r['receiver'] == target_user for r in reqs):
                    st.warning("你已送出過邀請，請等待回應。")
                else:
                    reqs.append({"id": str(uuid.uuid4()), "sender": st.session_state.current_user, "receiver": target_user, "reason": reason})
                    backend.db_write(backend.DB_REQUESTS, reqs); st.success("邀請已送出！")
    
    st.divider()
    st.subheader(f"🗂️ {target_user} 的卡冊展覽館")
    target_db = f"collection_{target_user}.json"
    data = backend.db_read(target_db, [])
    
    if not data: 
        st.info("對方尚未登錄任何卡片。")
    else:
        fav_cards = [c for c in data if c.get('is_favorite')]
        other_cards = [c for c in data if not c.get('is_favorite')]
        
        if fav_cards:
            st.markdown("### ⭐ 主打星 (最愛卡牌)")
            cols = st.columns(4)
            for idx, card in enumerate(fav_cards):
                with cols[idx % 4]:
                    with st.container(border=True):
                        if card.get('local_img') and os.path.exists(card['local_img']): st.image(card['local_img'])
                        st.markdown(f"**{card['name']}**")
                        st.caption(f"系列: {card.get('series_full', '')}")
                        if card.get('on_sale'): st.error("🔥 待售中")
            st.divider()
            
        if other_cards:
            st.markdown("### 🗂️ 其他收藏")
            cols = st.columns(4)
            for idx, card in enumerate(other_cards):
                with cols[idx % 4]:
                    with st.container(border=True):
                        if card.get('local_img') and os.path.exists(card['local_img']): st.image(card['local_img'])
                        st.markdown(f"**{card['name']}**")
                        st.caption(f"系列: {card.get('series_full', '')}")
                        if card.get('on_sale'): st.error("🔥 待售中")

def page_admin_dashboard():
    st.title("🛡️ 卡牌轉生所 - 系統總後台")
    st.error("⚠️ 警告：您目前擁有最高管理員權限，操作將直接影響真實數據。")
    total_users, total_posts, total_cards = backend.get_system_stats()
    
    c1, c2, c3 = st.columns(3)
    c1.metric("註冊訓練家總數", f"{total_users} 人")
    c2.metric("轉生卡牌總張數", f"{total_cards} 張")
    c3.metric("社群貼文總數", f"{total_posts} 篇")
    
    st.divider()
    tab1, tab2 = st.tabs(["👤 用戶管理系統", "📝 貼文內容審查"])
    
    with tab1:
        all_users = backend.get_all_users()
        for uid, info in all_users.items():
            with st.container(border=True):
                col1, col2, col3 = st.columns([1, 6, 2])
                with col1: render_clickable_avatar(info['username'], width=50)
                with col2: st.markdown(f"**{info['username']}** ({info['email']})")
                with col3:
                    if info['username'] == "admin": st.success("👑 最高管理員")
                    else:
                        if st.button("🚫 強制刪除帳號", key=f"admin_del_u_{uid}"):
                            backend.delete_user_admin(info['username']); st.rerun()

    with tab2:
        all_posts = backend.get_all_posts()
        for post in all_posts:
            with st.container(border=True):
                colA, colB = st.columns([8, 2])
                with colA:
                    st.markdown(f"**{post['author']}** · {post['timestamp']}")
                    st.write(post['content'])
                with colB:
                    if st.button("🗑️ 強制下架貼文", key=f"admin_del_p_{post['id']}"):
                        backend.delete_post_admin(post['id']); st.rerun()

# ================= 系統主路由 =================
if not st.session_state.logged_in:
    login_register_screen()
else:
    with st.sidebar:
        # 🌟 圓黑體 Logo 放側邊欄最頂端
        st.markdown('<div class="sidebar-logo">卡牌轉生所</div>', unsafe_allow_html=True)
        # 🌟 讓大頭貼和歡迎字樣置中
        st.markdown(f'<div style="text-align:center;"><img src="{backend.get_avatar(st.session_state.current_user)}" width="100" height="100" style="border-radius:50%; object-fit:cover; margin-bottom:10px;"></div>', unsafe_allow_html=True)
        st.markdown(f'<h3 style="text-align:center;">歡迎, {st.session_state.current_user}</h3>', unsafe_allow_html=True)
        
        req_c, msg_c = backend.get_notifications(st.session_state.current_user)
        if req_c > 0 or msg_c > 0:
            st.markdown(f"""
            <div style="background-color:#FF4B4B; color:white; padding:10px; border-radius:10px; text-align:center; margin-bottom:15px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                <b>🔔 新通知</b><br>
                {'💬 '+str(msg_c)+' 則未讀訊息<br>' if msg_c > 0 else ''}
                {'👤 '+str(req_c)+' 個交友邀請' if req_c > 0 else ''}
            </div>
            """, unsafe_allow_html=True)
        
        nav_options = ["🏠 我的卡冊", "🔍 尋找卡片", "🌐 社群大廳", "👥 好友與私訊"]
        if st.session_state.current_user == "admin": nav_options.append("🛡️ 系統後台")
        nav_options.append("⚙️ 個人設定")
        
        page = st.radio("導覽", nav_options, label_visibility="collapsed")
        
        st.divider()
        if st.button("🚪 登出", use_container_width=True):
            st.session_state.logged_in, st.session_state.view_target = False, None
            st.query_params.clear() 
            st.rerun()
            
    if st.session_state.view_target: page_view_user(st.session_state.view_target)
    else:
        if page == "🏠 我的卡冊": page_my_collection()
        elif page == "🔍 尋找卡片": page_search_cards()
        elif page == "🌐 社群大廳": page_community()
        elif page == "👥 好友與私訊": page_friends()
        elif page == "🛡️ 系統後台": page_admin_dashboard()

        elif page == "⚙️ 個人設定": page_settings()

import os
import json
import random
import re
import datetime
import urllib.parse
import requests
from flask import Flask, render_template_string, request, jsonify, session, redirect, url_for

app = Flask(__name__)
app.secret_key = "NEO_AI_SINGLE_FILE_KEY_2026"

DB_FILE = "users_db.json"

# --- ШАБЛОНЫ ИНТЕРФЕЙСА (HTML/CSS/JS) ПРЯМО В КОДЕ ---

AUTH_HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Neo-AI — Authorization</title>
    <style>
        body { background: #080808; color: #00FF00; font-family: 'Consolas', monospace; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .auth-box { width: 320px; padding: 30px; border: 1px solid #00FF00; background: #0a0a0a; box-shadow: 0 0 15px rgba(0,255,0,0.2); text-align: center; }
        h2 { font-size: 22px; margin-bottom: 25px; letter-spacing: 2px; }
        input { width: 90%; padding: 10px; margin: 10px 0; background: #111; border: 1px solid #00FF00; color: #00FF00; font-family: 'Consolas'; outline: none; }
        button { width: 97%; padding: 12px; margin: 10px 0; background: #00FF00; border: none; color: black; font-weight: bold; cursor: pointer; font-family: 'Consolas'; }
        button.reg-btn { background: transparent; border: 1px solid #00FF00; color: #00FF00; }
        button:hover { opacity: 0.8; }
    </style>
</head>
<body>
    <div class="auth-box">
        <h2>SYSTEM ACCESS</h2>
        <input type="text" id="username" placeholder="Имя пользователя">
        <input type="password" id="password" placeholder="Пароль">
        <button onclick="sendAuth('login')">ВОЙТИ</button>
        <button class="reg-btn" onclick="sendAuth('register')">ЗАРЕГИСТРИРОВАТЬСЯ</button>
    </div>
    <script>
        async function sendAuth(action) {
            const u = document.getElementById('username').value;
            const p = document.getElementById('password').value;
            const res = await fetch('/auth', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action, username: u, password: p})
            });
            const data = await res.json();
            if (data.status === 'success') {
                if(action === 'login') window.location.href = '/';
                else alert(data.message);
            } else {
                alert(data.message);
            }
        }
    </script>
</body>
</html>
"""

INDEX_HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Neo-AI Terminal</title>
    <style>
        body { background: #080808; color: #00FF00; font-family: 'Consolas', monospace; margin: 0; display: flex; height: 100vh; }
        .sidebar { width: 240px; background: #0a0a0a; border-right: 1px solid #00FF00; display: flex; flex-direction: column; padding: 15px; }
        .user-tag { font-weight: bold; text-align: center; margin-bottom: 15px; }
        .btn-new { background: transparent; border: 1px solid #00FF00; color: #00FF00; padding: 10px; width: 100%; cursor: pointer; margin-bottom: 20px; font-family: 'Consolas'; }
        .chat-list { flex-grow: 1; overflow-y: auto; }
        .chat-item { padding: 10px; background: #1a1a1a; border: 1px solid transparent; margin-bottom: 5px; cursor: pointer; text-align: left; color: #00FF00; width: 100%; font-family: 'Consolas'; }
        .chat-item.active { border-color: #00FF00; background: #222; }
        .main { flex-grow: 1; display: flex; flex-direction: column; padding: 20px; }
        .top-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
        .workspace { display: flex; flex-grow: 1; gap: 15px; height: 60%; }
        .terminal { flex: 3; background: #0f0f0f; border: 1px solid #00FF00; padding: 15px; overflow-y: auto; white-space: pre-wrap; font-size: 14px; }
        .img-viewer { flex: 2; background: #0f0f0f; border: 1px solid #00FF00; display: flex; justify-content: center; align-items: center; position: relative; }
        .img-viewer img { max-width: 95%; max-height: 95%; object-fit: contain; }
        .img-placeholder { color: #555; font-size: 12px; }
        .input-bar { margin-top: 15px; display: flex; gap: 10px; }
        .input-bar input { flex-grow: 1; background: #111; border: 1px solid #00FF00; color: #00FF00; padding: 15px; font-family: 'Consolas'; outline: none; }
        .input-bar button { background: #00FF00; color: black; border: none; padding: 0 25px; font-weight: bold; cursor: pointer; font-family: 'Consolas'; }
        .controls { margin-bottom: 10px; display: flex; gap: 15px; font-size: 12px; }
        .loader { display: none; color: yellow; margin-bottom: 5px; }
    </style>
</head>
<body>
    <div class="sidebar">
        <div class="user-tag">👤 {{ username.upper() }}</div>
        <button class="btn-new" onclick="createNewChat()">+ NEW SESSION</button>
        <div class="chat-list" id="chatList">
            {% for c in chats.keys() %}
                <button class="chat-item {% if c == current_chat %}active{% endif %}" onclick="selectChat('{{c}}')">{{c}}</button>
            {% endfor %}
        </div>
        <a href="/logout" style="color: red; text-decoration: none; font-size: 12px; text-align: center; margin-top: 10px;">ВЫЙТИ</a>
    </div>

    <div class="main">
        <div class="top-bar">
            <h3 id="sessionHeader">>> SESSION: {{ current_chat.upper() }}</h3>
            <div>
                <button onclick="copyChat()" style="background:#111; color:#00FF00; border:1px solid #00FF00; padding:5px 10px; cursor:pointer;">✂️ Копировать</button>
            </div>
        </div>

        <div class="controls">
            <label><input type="checkbox" id="codeMode"> РЕЖИМ КОДА</label>
        </div>

        <div class="loader" id="loader">>> EXECUTING REQUEST... PLEASE WAIT...</div>

        <div class="workspace">
            <div class="terminal" id="terminal"></div>
            <div class="img-viewer" id="imgViewer">
                <div class="img-placeholder" id="imgPlaceholder">Здесь будет ваша картинка</div>
            </div>
        </div>

        <div class="input-bar">
            <input type="text" id="userInput" placeholder="Напишите вопрос или 'нарисуй...'..." onkeydown="if(event.key==='Enter') executeRequest()">
            <button onclick="executeRequest()">EXECUTE</button>
        </div>
    </div>

    <script>
        async function loadHistory() {
            const res = await fetch('/get_history');
            const history = await res.json();
            const term = document.getElementById('terminal');
            term.innerHTML = '';
            document.getElementById('imgViewer').innerHTML = '<div class="img-placeholder" id="imgPlaceholder">Здесь будет ваша картинка</div>';

            history.forEach(msg => {
                if (msg.role === 'user') {
                    term.innerHTML += `>>> ${msg.content}\\n\\n`;
                } else {
                    if (msg.content.startsWith('IMAGE_URL:')) {
                        const url = msg.content.replace('IMAGE_URL:', '');
                        term.innerHTML += `SYSTEM: Картинка сгенерирована.\\n\\n`;
                        renderImage(url);
                    } else {
                        term.innerHTML += `RESP: ${msg.content}\\n\\n`;
                    }
                }
            });
            term.scrollTop = term.scrollHeight;
        }

        async function executeRequest() {
            const input = document.getElementById('userInput');
            const prompt = input.value.trim();
            if(!prompt) return;

            input.value = '';
            const term = document.getElementById('terminal');
            term.innerHTML += `>>> ${prompt}\\n\\n`;
            term.scrollTop = term.scrollHeight;

            document.getElementById('loader').style.display = 'block';
            const codeMode = document.getElementById('codeMode').checked;

            const res = await fetch('/execute', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ prompt, code_mode: codeMode })
            });
            const data = await res.json();
            document.getElementById('loader').style.display = 'none';

            if(data.error) {
                term.innerHTML += `ERR: ${data.error}\\n\\n`;
            } else if (data.type === 'image') {
                term.innerHTML += `SYSTEM: Изображение успешно создано!\\n\\n`;
                renderImage(data.url);
            } else {
                term.innerHTML += `RESP: ${data.response}\\n\\n`;
            }
            term.scrollTop = term.scrollHeight;
        }

        function renderImage(url) {
            const viewer = document.getElementById('imgViewer');
            viewer.innerHTML = `<img src="${url}" alt="AI Image"><br><a href="${url}" target="_blank" style="position:absolute; bottom:10px; background:black; color:#00FF00; padding:5px; border:1px solid #00FF00; text-decoration:none; font-size:12px;">💾 Открыть оригинал</a>`;
        }

        async function createNewChat() {
            const res = await fetch('/create_chat', { method: 'POST' });
            const data = await res.json();
            if(data.status === 'success') {
                location.reload();
            }
        }

        async function selectChat(name) {
            await fetch('/select_chat', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ chat_name: name })
            });
            location.reload();
        }

        function copyChat() {
            const text = document.getElementById('terminal').innerText;
            navigator.clipboard.writeText(text);
            alert("Текст чата скопирован!");
        }

        window.onload = loadHistory;
    </script>
</body>
</html>
"""

# --- ЛОГИКА СЕРВЕРА (БЭКЕНД) ---

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                db = json.load(f)
                today = str(datetime.date.today())
                for user, data in db.items():
                    if "chats" not in data or not data["chats"]:
                        data["chats"] = {"Чат 1": []}
                    if "global_memory" not in data:
                        data["global_memory"] = []
                    if "limits" not in data or not isinstance(data["limits"], dict):
                        data["limits"] = {"date": today, "messages": 0, "images": 0}
                return db
        except Exception:
            return {}
    return {}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def check_limits_reset(user_data):
    today = str(datetime.date.today())
    if "limits" not in user_data:
        user_data["limits"] = {"date": today, "messages": 0, "images": 0}
    if user_data["limits"].get("date") != today:
        user_data["limits"]["date"] = today
        user_data["limits"]["messages"] = 0
        user_data["limits"]["images"] = 0

def translate_to_english(text):
    try:
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=en&dt=t&q={urllib.parse.quote(text)}"
        res = requests.get(url, timeout=5).json()
        return "".join([sentence[0] for sentence in res[0]])
    except Exception:
        return text

def is_image_request(text):
    keywords = ["нарис", "сгенер", "изобраз", "картинка", "фото", "картинку", "сделай", "сделаа", "покажи", "создай"]
    text_lower = text.lower()
    return any(kw in text_lower for kw in keywords)


@app.route('/')
def index():
    if "username" not in session:
        return redirect(url_for('auth'))
    
    db = load_db()
    user_data = db.get(session["username"])
    if not user_data:
        return redirect(url_for('auth'))
        
    current_chat = session.get("current_chat")
    if not current_chat or current_chat not in user_data["chats"]:
        current_chat = list(user_data["chats"].keys())[0]
        session["current_chat"] = current_chat

    return render_template_string(INDEX_HTML, username=session["username"], chats=user_data["chats"], current_chat=current_chat)


@app.route('/auth', methods=['GET', 'POST'])
def auth():
    if request.method == 'POST':
        data = request.json
        action = data.get("action")
        user = data.get("username", "").strip()
        pwd = data.get("password", "").strip()

        if not user or not pwd:
            return jsonify({"status": "error", "message": "Заполните все поля!"})

        db = load_db()

        if action == "login":
            if user in db and db[user].get("password") == pwd:
                session["username"] = user
                session["current_chat"] = list(db[user]["chats"].keys())[0]
                return jsonify({"status": "success"})
            return jsonify({"status": "error", "message": "Неверное имя или пароль!"})

        elif action == "register":
            if user in db:
                return jsonify({"status": "error", "message": "Пользователь уже существует!"})
            db[user] = {
                "password": pwd,
                "chats": {"Чат 1": []},
                "global_memory": [],
                "limits": {"date": str(datetime.date.today()), "messages": 0, "images": 0}
            }
            save_db(db)
            return jsonify({"status": "success", "message": "Регистрация успешна! Войдите."})

    return render_template_string(AUTH_HTML)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth'))


@app.route('/create_chat', methods=['POST'])
def create_chat():
    if "username" not in session: return jsonify({"status": "error"})
    db = load_db()
    user_data = db[session["username"]]
    
    chat_count = len(user_data["chats"]) + 1
    name = f"Чат {chat_count}"
    user_data["chats"][name] = []
    
    save_db(db)
    session["current_chat"] = name
    return jsonify({"status": "success", "chat_name": name})


@app.route('/select_chat', methods=['POST'])
def select_chat():
    if "username" not in session: return jsonify({"status": "error"})
    chat_name = request.json.get("chat_name")
    session["current_chat"] = chat_name
    return jsonify({"status": "success"})


@app.route('/get_history', methods=['GET'])
def get_history():
    if "username" not in session: return jsonify([])
    db = load_db()
    chat = session.get("current_chat")
    return jsonify(db[session["username"]]["chats"].get(chat, []))


@app.route('/execute', methods=['POST'])
def execute():
    if "username" not in session: return jsonify({"error": "Unauthorized"})
    
    prompt = request.json.get("prompt", "").strip()
    code_mode = request.json.get("code_mode", False)
    
    if not prompt: return jsonify({"error": "Пустой запрос"})
    
    db = load_db()
    user_data = db[session["username"]]
    check_limits_reset(user_data)
    current_chat = session.get("current_chat")
    
    if is_image_request(prompt):
        if user_data["limits"]["images"] >= 15:
            return jsonify({"error": "Превышен суточный лимит картинок (15 в день)!"})
        
        user_data["limits"]["images"] += 1
        
        clean_prompt = re.sub(r'(сделай|нарисуй|сгенерируй|изобрази|покажи|создай|картинку|картинка|изображение|фото)', '', prompt, flags=re.IGNORECASE).strip()
        if not clean_prompt: clean_prompt = "beautiful high quality render"
        
        english_prompt = translate_to_english(clean_prompt)
        if "аниме" in prompt.lower() or "anime" in prompt.lower():
            english_prompt += ", anime style, studio ghibli, detailed 2d illustration"
        else:
            english_prompt += ", photography, highly detailed, realistic, cinematic lighting"
            
        seed = random.randint(111111, 999999)
        img_url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(english_prompt)}?width=800&height=800&model=flux&seed={seed}&nologo=true"
        
        user_data["chats"][current_chat].append({"role": "user", "content": prompt})
        user_data["chats"][current_chat].append({"role": "assistant", "content": f"IMAGE_URL:{img_url}"})
        save_db(db)
        
        return jsonify({"type": "image", "url": img_url, "prompt": prompt})
        
    else:
        if user_data["limits"]["messages"] >= 1000:
            return jsonify({"error": "Превышен суточный лимит сообщений (1000 в день)!"})
            
        user_data["limits"]["messages"] += 1
        
        system_instructions = "Ты — 'Neo AI'. Твой создатель и разработчик — 'IK'."
        if code_mode:
            system_instructions += " Ты работаешь в строгом РЕЖИМЕ КОДА. Выдавай ТОЛЬКО чистый код."
            
        global_context = "Память: " + " | ".join(user_data.get("global_memory", [])[-5:])
        
        # Строим контекст диалога для ИИ
        full_prompt = f"{system_instructions}\n{global_context}\n\nИстория диалога:\n"
        for msg in user_data["chats"][current_chat][-6:]: # Берем последние 6 сообщений для скорости
            role_label = "Пользователь" if msg["role"] == "user" else "ИИ"
            full_prompt += f"{role_label}: {msg['content']}\n"
        full_prompt += f"Пользователь: {prompt}\nИИ:"

        response = "Линия перегружена. Попробуйте еще раз."
        
        # Используем сверхбыстрый и стабильный бесплатный шлюз-роутер
        try:
            payload = {
                "prompt": full_prompt,
                "model": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo", # Быстрая хакерская модель
                "temperature": 0.7,
                "max_tokens": 1000
            }
            # Отправляем запрос на сверхбыстрый бесплатный бэкенд-шлюз
            api_res = requests.post("https://api.deepinfra.com/v1/openai/chat/completions", 
                                    json={"model": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo", 
                                          "messages": [{"role": "user", "content": full_prompt}]}, 
                                    timeout=8)
            if api_res.status_code == 200:
                response = api_res.json()["choices"][0]["message"]["content"]
        except Exception:
            # Запасной шлюз №2 на случай сбоя
            try:
                fallback_url = f"https://text.pollinations.ai/{urllib.parse.quote(full_prompt)}"
                fallback_res = requests.get(fallback_url, timeout=7)
                if fallback_res.status_code == 200:
                    response = fallback_res.text
            except Exception:
                response = "Все бесплатные серверы сейчас перегружены запросами. Пожалуйста, нажмите EXECUTE еще раз через пару секунд."
            
        user_data["chats"][current_chat].append({"role": "user", "content": prompt})
        user_data["chats"][current_chat].append({"role": "assistant", "content": response})
        
        if len(prompt) > 10:
            user_data["global_memory"].append(f"User: {prompt[:40]}...")
            
        save_db(db)
        return jsonify({"type": "text", "response": response})


if __name__ == '__main__':
    app.run(debug=True, port=5000)

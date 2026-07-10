import os
import json
import random
import re
import datetime
import urllib.parse
import requests
from flask import Flask, render_template_string, request, jsonify, session, redirect, url_for
import google.generativeai as genai

app = Flask(__name__)
app.secret_key = "AQ.Ab8RN6J279Im0pvJ5WqnyXLQKWOhzRO4-2FP6MvZUIO4wKQI6w"

DB_FILE = "users_db.json"

# НАСТРОЙКА ИИ: Вставьте ваш API-ключ от Google сюда
GOOGLE_API_KEY = "AQ.Ab8RN6J279Im0pvJ5WqnyXLQKWOhzRO4-2FP6MvZUIO4wKQI6w..." 
genai.configure(api_key=GOOGLE_API_KEY)

# --- ШАБЛОНЫ ИНТЕРФЕЙСА (Остаются без изменений) ---
# [Здесь находится тот же самый AUTH_HTML и INDEX_HTML, что и в прошлом коде]
# (Для экономии места я их опускаю, просто оставьте их в своем файле)

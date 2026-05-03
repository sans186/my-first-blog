import json
from flask import Blueprint, render_template, current_app

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def home():
    # 读取日志列表传递给主页
    with open(current_app.config['LOGS_JSON_PATH'], 'r', encoding='utf-8') as f:
        logs = json.load(f)
    return render_template('home.html', logs=logs)

@main_bp.route('/game')
def game():
    return render_template('game.html')
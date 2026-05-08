import json, random
from flask import Blueprint, render_template, current_app

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def home():
    with open(current_app.config['LOGS_JSON_PATH'], 'r', encoding='utf-8') as f:
        logs = json.load(f)

    # 为没有自定义封面的日志随机指定一张默认封面（1~10）
    for log in logs:
        if not log.get('cover'):
            log['random_cover_num'] = random.randint(1, 10)
        else:
            log['random_cover_num'] = None

    return render_template('home.html', logs=logs)

@main_bp.route('/game')
def game():
    return render_template('game.html')
import os, json, math
from flask import Blueprint, render_template, jsonify, request, current_app, send_from_directory

anime_bp = Blueprint('anime', __name__)

def get_sorted_anime_dirs():
    data_path = current_app.config['ANIME_DATA_PATH']
    if not os.path.exists(data_path):
        return []
    dirs = [d for d in os.listdir(data_path)
            if os.path.isdir(os.path.join(data_path, d)) and
               os.path.exists(os.path.join(data_path, d, 'info.json'))]
    dirs.sort()
    return dirs

def parse_anime_info(dir_name):
    data_path = current_app.config['ANIME_DATA_PATH']
    info_path = os.path.join(data_path, dir_name, 'info.json')
    if os.path.exists(info_path):
        with open(info_path, 'r', encoding='utf-8') as f:
            info = json.load(f)
    else:
        info = {"name": dir_name, "num": "", "time": "", "description": ""}
    info['cover_url'] = f"/anime/cover/{dir_name}"
    info['dir_name'] = dir_name
    return info

@anime_bp.route('/')
def anime_page():
    # 获取最新一条日志（用于顶部推荐卡片）
    from blueprints.log import read_logs   # 避免循环引用，延迟导入
    logs = read_logs()
    latest_log = logs[-1] if logs else None
    return render_template('anime.html', latest_log=latest_log)

@anime_bp.route('/api/list')
def api_anime_list():
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config['ANIMES_PER_PAGE']
    all_dirs = get_sorted_anime_dirs()
    total = len(all_dirs)
    start = (page - 1) * per_page
    end = start + per_page
    page_dirs = all_dirs[start:end]

    animes = []
    for d in page_dirs:
        info = parse_anime_info(d)
        animes.append({
            "name": info.get("name", d),
            "num": info.get("num", ""),
            "time": info.get("time", ""),
            "description": info.get("description", ""),
            "cover_url": info['cover_url'],
            "dir_name": d
        })

    return jsonify({
        "animes": animes,
        "has_next": end < total,
        "page": page,
        "total_pages": math.ceil(total / per_page) if per_page else 1
    })

@anime_bp.route('/cover/<path:dir_name>')
def serve_cover(dir_name):
    data_path = current_app.config['ANIME_DATA_PATH']
    safe_dir = os.path.normpath(dir_name).replace('\\', '/')
    cover_path = os.path.join(data_path, safe_dir, 'cover.jpg')
    if os.path.exists(cover_path):
        return send_from_directory(os.path.join(data_path, safe_dir), 'cover.jpg')
    # 尝试 png 格式
    cover_path_png = os.path.join(data_path, safe_dir, 'cover.png')
    if os.path.exists(cover_path_png):
        return send_from_directory(os.path.join(data_path, safe_dir), 'cover.png')
    return send_from_directory('static/images', 'default_cover.png')
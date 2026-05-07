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
    info['cover_url'] = f"/info_container_hd/{dir_name}/cover.jpg"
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

@anime_bp.route('/<dir_name>')
def anime_detail(dir_name):
    data_path = current_app.config['ANIME_DATA_PATH']
    dir_path = os.path.join(data_path, dir_name)

    # 安全检查：防止目录遍历攻击
    real_path = os.path.realpath(dir_path)
    real_data = os.path.realpath(data_path)
    if not real_path.startswith(real_data):
        return "禁止访问", 403

    info_path = os.path.join(dir_path, 'info.json')
    if not os.path.exists(info_path):
        return "动画不存在", 404

    with open(info_path, 'r', encoding='utf-8') as f:
        info = json.load(f)

    # 构建角色列表（保证图片存在性）
    characters = []
    if 'characters' in info:
        for key, char in info['characters'].items():
            char_name = char.get('name', '')
            # 尝试找角色图片，优先 jpg，其次 png
            img_ext = '.jpg'
            img_path = os.path.join(dir_path, char_name + img_ext)
            if not os.path.exists(img_path):
                img_ext = '.png'
                img_path = os.path.join(dir_path, char_name + img_ext)
                if not os.path.exists(img_path):
                    img_ext = None  # 没图片，用占位图
            characters.append({
                'name': char_name,
                'cv_info': char.get('cv_info', ''),
                'img_url': f"/anime_data/{dir_name}/{char_name}{img_ext}" if img_ext else None
            })

    anime = {
        'name': info.get('name', dir_name),
        'num': info.get('num', ''),
        'time': info.get('time', ''),
        'description': info.get('description', ''),
        'cover_url': f"/info_container_hd/{dir_name}/cover.jpg",
        'dir_name': dir_name,
        'characters': characters
    }

    # 读取字体配置（仅用于动画内页）
    from blueprints.admin import load_site_config  # 如果无法直接导入，请看下方备选方案
    site_config = load_site_config()
    typo = site_config.get('typography', {})
    return render_template('anime_inner.html', anime=anime, typo=typo)
import os, json
from flask import Blueprint, jsonify,render_template, request, redirect, url_for, session, flash, current_app
from functools import wraps
from blueprints.log import read_comments, write_comments


admin_bp = Blueprint('admin', __name__, url_prefix='/manager')

ADMIN_PASSWORD = '987498'  # 可修改

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function

def load_site_config():
    config_path = os.path.join(current_app.root_path, 'data', 'site_config.json')
    default_config = {"main_bg": "images/main.png", "secondary_bgs": [], "about_text": ""}
    if not os.path.exists(config_path):
        return default_config
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    # 兼容旧格式：如果 main_bg 只是文件名（无 '/'），补全目录
    main_bg = config.get('main_bg', 'main.png')
    if '/' not in main_bg:
        # 检查图片或视频目录下是否存在该文件
        if os.path.exists(os.path.join(current_app.static_folder, 'images', main_bg)):
            config['main_bg'] = 'images/' + main_bg
        elif os.path.exists(os.path.join(current_app.static_folder, 'videos', main_bg)):
            config['main_bg'] = 'videos/' + main_bg
        else:
            config['main_bg'] = 'images/main.png'

    secondary_bgs = config.get('secondary_bgs', [])
    new_secondary = []
    for s in secondary_bgs:
        if '/' in s:
            new_secondary.append(s)
        else:
            if os.path.exists(os.path.join(current_app.static_folder, 'images', s)):
                new_secondary.append('images/' + s)
            elif os.path.exists(os.path.join(current_app.static_folder, 'videos', s)):
                new_secondary.append('videos/' + s)
            # 文件不存在的直接丢弃
    config['secondary_bgs'] = new_secondary
    # 在 return config 之前添加
    config.setdefault('effects', {
        "meteor": True,
        "sakura": True,
        "rain": False,
        "snow": False
    })
    config.setdefault('log_theme', 'dark')
    return config

def save_site_config(config):
    config_path = os.path.join(current_app.root_path, 'data', 'site_config.json')
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

def read_logs():
    with open(current_app.config['LOGS_JSON_PATH'], 'r', encoding='utf-8') as f:
        return json.load(f)

def write_logs(logs):
    with open(current_app.config['LOGS_JSON_PATH'], 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        pwd = request.form.get('password', '')
        if pwd == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin.dashboard'))
        flash('密码错误', 'error')
    return render_template('admin/login.html')

@admin_bp.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('main.home'))

@admin_bp.route('/')
@login_required
def dashboard():
    logs = read_logs()
    logs_count = len(logs)
    comments_count = 0
    comments_dir = os.path.join(current_app.root_path, 'data', 'comments')
    if os.path.isdir(comments_dir):
        for fname in os.listdir(comments_dir):
            if fname.endswith('.json'):
                try:
                    with open(os.path.join(comments_dir, fname), 'r', encoding='utf-8') as f:
                        comments_count += len(json.load(f))
                except:
                    pass
    images_dir = os.path.join(current_app.static_folder, 'images')
    videos_dir = os.path.join(current_app.static_folder, 'videos')
    bg_count = 0
    for d in [images_dir, videos_dir]:
        if os.path.isdir(d):
            bg_count += len([f for f in os.listdir(d) if f.endswith(('.png','.mp4'))])
    return render_template('admin/dashboard.html', logs_count=logs_count, comments_count=comments_count, bg_count=bg_count)

@admin_bp.route('/edit_about', methods=['GET', 'POST'])
@login_required
def edit_about():
    config = load_site_config()
    if request.method == 'POST':
        config['about_text'] = request.form.get('about_text', '')
        save_site_config(config)
        flash('关于文字已更新', 'success')
        return redirect(url_for('admin.dashboard'))
    return render_template('admin/edit_about.html', about_text=config.get('about_text', ''))

import os, json

@admin_bp.route('/bg_manager', methods=['GET', 'POST'])
@login_required
def bg_manager():
    images_dir = os.path.join(current_app.static_folder, 'images')
    videos_dir = os.path.join(current_app.static_folder, 'videos')

    main_candidates = []
    secondary_candidates = []

    # 按原规则扫描（main 前缀为主候选，secondary 前缀为次候选）
    if os.path.isdir(images_dir):
        for f in os.listdir(images_dir):
            if not f.endswith('.png'):
                continue
            if f.startswith('main'):
                main_candidates.append('images/' + f)
            elif f.startswith('secondary'):
                secondary_candidates.append('images/' + f)

    if os.path.isdir(videos_dir):
        for f in os.listdir(videos_dir):
            if not f.endswith('.mp4'):
                continue
            if f.startswith('main'):
                main_candidates.append('videos/' + f)
            elif f.startswith('secondary'):
                secondary_candidates.append('videos/' + f)

    def sort_key(path):
        filename = path.split('/')[-1]
        num_part = filename.replace('secondary', '').replace('.png', '').replace('.mp4', '')
        try:
            return int(num_part)
        except:
            return 0
    secondary_candidates.sort(key=sort_key)

    config = load_site_config()
    current_main = config.get('main_bg', 'images/main.png')
    current_secondary = config.get('secondary_bgs', [])

    # 关键修复：如果当前主背景文件存在但不在扫描出的候选列表中（比如交换后变成了 secondaryX.mp4），
    # 将其插入 main_candidates，保证页面显示和保存时不会丢失
    if current_main not in main_candidates:
        main_path = os.path.join(current_app.static_folder, current_main)
        if os.path.exists(main_path):
            main_candidates.insert(0, current_main)   # 放到首位方便选择
        else:
            # 文件已丢失，回退到第一个候选或默认
            current_main = main_candidates[0] if main_candidates else 'images/main.png'
            config['main_bg'] = current_main
            save_site_config(config)

    # 清理小背景列表中已不存在的文件
    valid_secondary = [s for s in current_secondary if s in secondary_candidates]
    config['secondary_bgs'] = valid_secondary
    save_site_config(config)

    if request.method == 'POST':
        main_bg = request.form.get('main_bg', '')
        selected_secondary = request.form.getlist('secondary_bgs')[:5]

        # 验证主背景文件真实存在且格式正确
        if not main_bg or not os.path.exists(os.path.join(current_app.static_folder, main_bg)):
            flash('主背景文件不存在', 'error')
            return redirect(url_for('admin.bg_manager'))
        ext = main_bg.rsplit('.', 1)[-1].lower()
        if ext not in ('png', 'mp4'):
            flash('主背景格式不正确', 'error')
            return redirect(url_for('admin.bg_manager'))

        valid_sel = []
        for s in selected_secondary:
            if os.path.exists(os.path.join(current_app.static_folder, s)) and s.rsplit('.', 1)[-1].lower() in ('png', 'mp4') and s != main_bg:
                valid_sel.append(s)

        config['main_bg'] = main_bg
        config['secondary_bgs'] = valid_sel
        save_site_config(config)
        flash('背景配置已更新', 'success')
        return redirect(url_for('admin.bg_manager'))

    main_pngs = [m for m in main_candidates if m.endswith('.png')]
    main_mp4s = [m for m in main_candidates if m.endswith('.mp4')]
    secondary_pngs = [s for s in secondary_candidates if s.endswith('.png')]
    secondary_mp4s = [s for s in secondary_candidates if s.endswith('.mp4')]

    return render_template('admin/bg_manager.html',
                           main_pngs=main_pngs,
                           main_mp4s=main_mp4s,
                           secondary_pngs=secondary_pngs,
                           secondary_mp4s=secondary_mp4s,
                           current_main=current_main,
                           current_secondary=valid_secondary)

# ===== 日志管理 =====
@admin_bp.route('/manage_logs')
@login_required
def manage_logs():
    logs = read_logs()
    return render_template('admin/manage_logs.html', logs=logs)

@admin_bp.route('/delete_log/<int:log_id>', methods=['POST'])
@login_required
def delete_log(log_id):
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        flash('日志不存在', 'error')
        return redirect(url_for('admin.manage_logs'))
    # 删除封面
    if log.get('cover'):
        cover_path = os.path.join(current_app.config['UPLOAD_FOLDER'], log['cover'])
        if os.path.exists(cover_path):
            os.remove(cover_path)
    logs = [item for item in logs if item.get('id') != log_id]
    write_logs(logs)
    flash('日志已删除', 'success')
    return redirect(url_for('admin.manage_logs'))

# ===== 评论管理 =====
@admin_bp.route('/manage_comments/<int:log_id>', methods=['GET', 'POST'])
@login_required
def manage_comments(log_id):
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        flash('日志不存在', 'error')
        return redirect(url_for('admin.manage_logs'))

    comments = read_comments(log_id)
    # 评论按时间倒序显示（最新的在前），并携带原始索引用于删除
    comments_with_index = []
    for idx in range(len(comments) - 1, -1, -1):
        comments_with_index.append({
            'index': idx,
            'time': comments[idx]['time'],
            'text': comments[idx]['text'],
            'is_author': comments[idx].get('is_author', False)
        })

    return render_template('admin/manage_comments.html', log=log, comments=comments_with_index)

@admin_bp.route('/upload_secondary', methods=['POST'])
@login_required
def upload_secondary():
    uploaded_files = request.files.getlist('files')
    if not uploaded_files:
        return jsonify({'success': False, 'error': '没有文件'}), 400

    # 1. 检查是否混合上传
    exts = {file.filename.rsplit('.', 1)[-1].lower() for file in uploaded_files if file.filename != ''}
    if not exts:
        return jsonify({'success': False, 'error': '没有有效文件'}), 400
    if len(exts) != 1:
        return jsonify({'success': False, 'error': '一次只能上传同类型文件（全是图片或全是视频）'}), 400
    ext = exts.pop()
    if ext not in ('png', 'mp4'):
        return jsonify({'success': False, 'error': '仅支持 png 和 mp4'}), 400

    # 2. 根据扩展名决定目录和前缀
    if ext == 'png':
        dst_dir = os.path.join(current_app.static_folder, 'images')
        prefix = 'secondary'
    else:
        dst_dir = os.path.join(current_app.static_folder, 'videos')
        prefix = 'secondary'

    # 3. 扫描当前最大编号
    max_num = 0
    if os.path.isdir(dst_dir):
        for fname in os.listdir(dst_dir):
            if fname.startswith(prefix) and fname.endswith('.' + ext):
                num_part = fname[len(prefix):-len(ext)-1]
                if num_part.isdigit():
                    max_num = max(max_num, int(num_part))

    new_files = []
    errors = []

    for file in uploaded_files:
        if file.filename == '':
            continue
        max_num += 1
        new_name = f'{prefix}{max_num}.{ext}'
        dst_path = os.path.join(dst_dir, new_name)
        os.makedirs(dst_dir, exist_ok=True)
        file.save(dst_path)
        new_files.append(new_name)

    # 同步更新 helper/config.json（如果存在）
    helper_config_path = os.path.join(current_app.root_path, 'helper', 'config.json')
    if os.path.exists(helper_config_path):
        import json
        with open(helper_config_path, 'r', encoding='utf-8') as f:
            helper_conf = json.load(f)
        key = 'img_num' if ext == 'png' else 'vid_num'
        helper_conf[key] = max_num
        with open(helper_config_path, 'w', encoding='utf-8') as f:
            json.dump(helper_conf, f, ensure_ascii=False, indent=2)

    if errors and not new_files:
        return jsonify({'success': False, 'error': '；'.join(errors)}), 400

    return jsonify({
        'success': True,
        'new_files': new_files,
        'errors': errors if errors else None
    })
@admin_bp.route('/swap_bg', methods=['POST'])
@login_required
def swap_bg():
    """交换主背景和一个小背景（仅修改 site_config.json，不重命名文件）"""
    data = request.get_json()
    main_file = data.get('main_file', '')
    secondary_file = data.get('secondary_file', '')

    if not main_file or not secondary_file:
        return jsonify({'success': False, 'error': '缺少参数'}), 400
    if main_file.rsplit('.', 1)[-1] != secondary_file.rsplit('.', 1)[-1]:
        return jsonify({'success': False, 'error': '只能交换同类型文件'}), 400

    # 检查物理文件是否存在
    main_path = os.path.join(current_app.static_folder, main_file)
    sec_path = os.path.join(current_app.static_folder, secondary_file)
    if not os.path.exists(main_path) or not os.path.exists(sec_path):
        return jsonify({'success': False, 'error': '文件不存在'}), 404

    config = load_site_config()
    current_main = config.get('main_bg')
    current_secondary = config.get('secondary_bgs', [])

    if current_main != main_file:
        return jsonify({'success': False, 'error': '主背景已变更，请刷新页面重试'}), 409

    # 从 secondary 列表中移除要交换成主背景的文件，并把原主背景加入列表
    if secondary_file in current_secondary:
        current_secondary.remove(secondary_file)
    current_secondary.append(main_file)

    config['main_bg'] = secondary_file
    config['secondary_bgs'] = current_secondary
    save_site_config(config)

    return jsonify({
        'success': True,
        'new_main_file': secondary_file,
        'new_secondary_file': main_file
    })

@admin_bp.route('/delete_secondary', methods=['POST'])
@login_required
def delete_secondary():
    """删除一个小背景文件（不能删主背景）"""
    data = request.get_json()
    file_path = data.get('file_path', '')

    if not file_path:
        return jsonify({'success': False, 'error': '缺少文件路径'}), 400

    # 确保不是主背景
    config = load_site_config()
    if file_path == config.get('main_bg'):
        return jsonify({'success': False, 'error': '不能删除当前主背景'}), 403

    # 检查文件是否存在
    abs_path = os.path.join(current_app.static_folder, file_path)
    if not os.path.exists(abs_path):
        return jsonify({'success': False, 'error': '文件不存在'}), 404

    # 物理删除
    os.remove(abs_path)

    # 从配置中移除引用
    if file_path in config.get('secondary_bgs', []):
        config['secondary_bgs'].remove(file_path)
        save_site_config(config)

    return jsonify({'success': True, 'message': '已删除'})

@admin_bp.route('/effects', methods=['GET', 'POST'])
@login_required
def effects():
    config = load_site_config()
    effects = config.get('effects', {})
    # 设置默认值
    effects.setdefault('meteor', True)
    effects.setdefault('sakura', True)
    effects.setdefault('rain', False)
    effects.setdefault('snow', False)
    effects.setdefault('rain_level', 'light')
    effects.setdefault('snow_level', 'light')
    effects.setdefault('weather_probability', 0.25)

    if request.method == 'POST':
        effects['meteor'] = request.form.get('meteor') == 'on'
        effects['sakura'] = request.form.get('sakura') == 'on'
        effects['rain'] = request.form.get('rain') == 'on'
        effects['snow'] = request.form.get('snow') == 'on'
        effects['rain_level'] = request.form.get('rain_level', 'light')
        effects['snow_level'] = request.form.get('snow_level', 'light')
        try:
            effects['weather_probability'] = float(request.form.get('weather_probability', 0.25))
        except ValueError:
            effects['weather_probability'] = 0.25
        config['effects'] = effects
        config['log_theme'] = request.form.get('log_theme', 'dark')
        save_site_config(config)
        flash('特效设置已更新', 'success')
        return redirect(url_for('admin.effects'))

    log_theme = config.get('log_theme', 'dark')
    return render_template('admin/effects.html', effects=effects, log_theme=log_theme)



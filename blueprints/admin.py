import os, json
from flask import Blueprint, jsonify,render_template, request, redirect, url_for, session, flash, current_app
from functools import wraps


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
    return render_template('admin/dashboard.html')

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
    # 1. 扫描两个目录
    images_dir = os.path.join(current_app.static_folder, 'images')
    videos_dir = os.path.join(current_app.static_folder, 'videos')

    main_candidates = []
    secondary_candidates = []

    # images 目录：只取 .png 且前缀 main / secondary
    if os.path.isdir(images_dir):
        for f in os.listdir(images_dir):
            if not f.endswith('.png'):
                continue
            if f.startswith('main'):
                main_candidates.append('images/' + f)
            elif f.startswith('secondary'):
                secondary_candidates.append('images/' + f)

    # videos 目录：只取 .mp4 且前缀 main / secondary
    if os.path.isdir(videos_dir):
        for f in os.listdir(videos_dir):
            if not f.endswith('.mp4'):
                continue
            if f.startswith('main'):
                main_candidates.append('videos/' + f)
            elif f.startswith('secondary'):
                secondary_candidates.append('videos/' + f)

    # 小背景按文件名中的数字排序（视频可能带数字，兼容处理）
    def sort_key(path):
        filename = path.split('/')[-1]
        # 提取 'secondary' 后面的数字，例如 secondary2.png -> 2
        num_part = filename.replace('secondary', '').replace('.png', '').replace('.mp4', '')
        try:
            return int(num_part)
        except:
            return 0
    secondary_candidates.sort(key=sort_key)

    # 2. 载入当前配置（兼容旧格式）
    config = load_site_config()
    # load_site_config 会帮我们补全为完整路径（见下文）

    if request.method == 'POST':
        # 接收完整路径
        main_bg = request.form.get('main_bg', '')
        selected_secondary = request.form.getlist('secondary_bgs')[:10]

        # 安全检查：确保提交的值在候选列表中
        if main_bg not in main_candidates:
            main_bg = main_candidates[0] if main_candidates else 'images/main.png'
        selected_secondary = [s for s in selected_secondary if s in secondary_candidates]

        config['main_bg'] = main_bg
        config['secondary_bgs'] = selected_secondary
        save_site_config(config)
        flash('背景配置已更新', 'success')
        return redirect(url_for('admin.bg_manager'))

    # GET 请求时，若当前配置的主背景不在候选列表中（如文件被删除），回退到第一个候选
    current_main = config.get('main_bg', '')
    if current_main not in main_candidates:
        current_main = main_candidates[0] if main_candidates else 'images/main.png'

    current_secondary = [s for s in config.get('secondary_bgs', []) if s in secondary_candidates]

    # 拆分小背景
    # 拆分主背景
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
                           current_secondary=current_secondary)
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

@admin_bp.route('/upload_secondary', methods=['POST'])
@login_required
def upload_secondary():
    """上传一个或多个文件作为新的小背景"""
    uploaded_files = request.files.getlist('files')
    if not uploaded_files:
        return jsonify({'success': False, 'error': '没有文件'}), 400

    # 读取 helper 配置（放在 helper/config.json）
    helper_config_path = os.path.join(current_app.root_path, 'helper', 'config.json')
    if not os.path.exists(helper_config_path):
        # 初始值
        img_num = 0
        vid_num = 0
    else:
        with open(helper_config_path, 'r', encoding='utf-8') as f:
            helper_config = json.load(f)
        img_num = helper_config.get('img_num', 0)
        vid_num = helper_config.get('vid_num', 0)

    new_files = []
    errors = []

    for file in uploaded_files:
        if file.filename == '':
            continue
        ext = file.filename.rsplit('.', 1)[-1].lower()
        if ext not in ('png', 'mp4'):
            errors.append(f'{file.filename}：不支持的文件格式')
            continue

        if ext == 'png':
            # 图片
            img_num += 1
            new_name = f'secondary{img_num}.png'
            dst_dir = os.path.join(current_app.static_folder, 'images')
        else:
            # 视频
            vid_num += 1
            new_name = f'secondary{vid_num}.mp4'
            dst_dir = os.path.join(current_app.static_folder, 'videos')

        dst_path = os.path.join(dst_dir, new_name)
        os.makedirs(dst_dir, exist_ok=True)
        file.save(dst_path)
        new_files.append(new_name)

    # 更新 helper/config.json
    with open(helper_config_path, 'w', encoding='utf-8') as f:
        json.dump({'img_num': img_num, 'vid_num': vid_num}, f, ensure_ascii=False, indent=2)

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
    """交换 main 和一个 secondary 文件（同类型）"""
    data = request.get_json()
    main_file = data.get('main_file', '')
    secondary_file = data.get('secondary_file', '')

    # 简单校验：都是合法路径，且后缀相同
    if not main_file or not secondary_file:
        return jsonify({'success': False, 'error': '缺少参数'}), 400
    if main_file.rsplit('.', 1)[-1] != secondary_file.rsplit('.', 1)[-1]:
        return jsonify({'success': False, 'error': '只能交换同类型文件'}), 400

    # 检查文件是否存在
    main_path = os.path.join(current_app.static_folder, main_file)
    secondary_path = os.path.join(current_app.static_folder, secondary_file)
    if not os.path.exists(main_path) or not os.path.exists(secondary_path):
        return jsonify({'success': False, 'error': '文件不存在'}), 404

    # 更新配置文件
    config = load_site_config()
    # 检查 main_file 是否确实是当前主背景
    current_main = config.get('main_bg')
    if current_main != main_file:
        # 如果当前主背景不是拖拽的那个，但为了简单，我们允许交换任何 main 候选
        # 但这里我们只交换实际的文件即可，配置里把主背景改为 secondary_file，
        # 并把 secondary_file 加入 secondary_bgs 列表，同时确保 main_file 还在 secondary 中
        pass

    # 执行交换：把主背景设置为 secondary_file
    config['main_bg'] = secondary_file
    # 从 secondary_bgs 中移除 secondary_file，并添加 main_file（如果原来不在里面）
    sec_list = config.get('secondary_bgs', [])
    if secondary_file in sec_list:
        sec_list.remove(secondary_file)
    if main_file not in sec_list:
        sec_list.append(main_file)
    config['secondary_bgs'] = sec_list
    save_site_config(config)

    return jsonify({'success': True, 'message': '交换成功'})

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
        save_site_config(config)
        flash('特效设置已更新', 'success')
        return redirect(url_for('admin.effects'))

    return render_template('admin/effects.html', effects=effects)
import os, json, time, bleach, re
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort, session
from werkzeug.utils import secure_filename
from bs4 import BeautifulSoup

log_bp = Blueprint('log', __name__)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# ---------- 管理员权限装饰器 ----------
def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('请先登录', 'error')
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[-1].lower() in ALLOWED_EXTENSIONS

def read_logs():
    with open(current_app.config['LOGS_JSON_PATH'], 'r', encoding='utf-8') as f:
        return json.load(f)

def write_logs(logs):
    with open(current_app.config['LOGS_JSON_PATH'], 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

def read_comments(log_id):
    comments_dir = os.path.join(current_app.root_path, 'data', 'comments')
    os.makedirs(comments_dir, exist_ok=True)
    filepath = os.path.join(comments_dir, f'{log_id}.json')
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def write_comments(log_id, comments):
    comments_dir = os.path.join(current_app.root_path, 'data', 'comments')
    os.makedirs(comments_dir, exist_ok=True)
    filepath = os.path.join(comments_dir, f'{log_id}.json')
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(comments, f, ensure_ascii=False, indent=2)

def sanitize_html(html_content):
    """白名单过滤，仅保留安全标签"""
    allowed_tags = ['p', 'strong', 'h2', 'br']
    return bleach.clean(html_content, tags=allowed_tags, strip=True)

def extract_headings(html_content):
    """提取 h2 标题文本及 ID"""
    soup = BeautifulSoup(html_content, 'html.parser')
    headings = []
    for idx, tag in enumerate(soup.find_all('h2')):
        text = tag.get_text(strip=True)
        if not text:
            continue
        anchor = f"heading-{idx}"
        headings.append({'text': text, 'anchor': anchor})
    return headings

# ---------- 路由 ----------
@log_bp.route('/')
def log_list():
    return redirect(url_for('main.home'))

@log_bp.route('/new', methods=['GET', 'POST'])
@admin_required
def new_log():
    return handle_log_editor()

@log_bp.route('/<int:log_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_log(log_id):
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        abort(404)
    return handle_log_editor(log)

def handle_log_editor(existing_log=None):
    """处理新建或编辑日志的通用函数"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content_html = request.form.get('content', '').strip()
        if not title or not content_html:
            flash('标题和内容不能为空', 'error')
            return render_template('log_editor.html', log=existing_log)

        # 清洗 HTML
        clean_content = sanitize_html(content_html)

        # 处理封面图片
        cover_file = request.files.get('cover')
        cover_filename = None
        cover_position = request.form.get('cover_position', '50')
        # 确保是 0-100 的数字
        try:
            cover_position = str(int(cover_position))
            if int(cover_position) < 0 or int(cover_position) > 100:
                cover_position = '50'
        except ValueError:
            cover_position = '50'

        old_cover = existing_log.get('cover') if existing_log else None

        if cover_file and cover_file.filename != '':
            if allowed_file(cover_file.filename):
                filename = secure_filename(cover_file.filename)
                timestamp = str(int(time.time()))
                cover_filename = f"{timestamp}_{filename}"
                cover_path = os.path.join(current_app.config['UPLOAD_FOLDER'], cover_filename)
                cover_file.save(cover_path)
                # 删除旧封面（如果存在且不同）
                if existing_log and old_cover and old_cover != cover_filename:
                    old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], old_cover)
                    if os.path.exists(old_path):
                        os.remove(old_path)
            else:
                flash('不支持的图片格式，请上传 jpg/png/gif/webp', 'error')
                return render_template('log_editor.html', log=existing_log)
        else:
            # 没有上传新封面，编辑时保留旧封面
            cover_filename = old_cover if existing_log else None

        logs = read_logs()
        if existing_log:
            # 更新已有日志
            existing_log['title'] = title
            existing_log['content'] = clean_content
            existing_log['cover'] = cover_filename
            existing_log['cover_position'] = cover_position
            existing_log['updated_time'] = time.strftime("%Y-%m-%d %H:%M:%S")
            write_logs(logs)
            flash('日志修改成功！', 'success')
            return redirect(url_for('log.log_detail', log_id=existing_log['id']))
        else:
            # 新建日志
            new_entry = {
                "id": max((item.get('id', 0) for item in logs), default=0) + 1,
                "title": title,
                "content": clean_content,
                "cover": cover_filename,
                "cover_position": cover_position,
                "created_time": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            logs.append(new_entry)
            write_logs(logs)
            flash('日志创建成功！', 'success')
            return redirect(url_for('main.home'))

    # GET 请求
    return render_template('log_editor.html', log=existing_log)

@log_bp.route('/<int:log_id>')
def log_detail(log_id):
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        abort(404)

    # 提取标题并给 h2 添加 id
    soup = BeautifulSoup(log['content'], 'html.parser')
    headings = []
    for idx, tag in enumerate(soup.find_all('h2')):
        anchor = f"heading-{idx}"
        tag['id'] = anchor
        headings.append({'text': tag.get_text(strip=True), 'anchor': anchor})
    log['content'] = str(soup)   # 覆盖为带 id 的 HTML

    comments = read_comments(log_id)
    comments = list(reversed(comments))
    return render_template('log_detail.html', log=log, headings=headings, comments=comments)

@log_bp.route('/<int:log_id>/delete', methods=['POST'])
@admin_required
def delete_log(log_id):
    # ... 保留原有删除逻辑 ...
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        abort(404)
    if log.get('cover'):
        cover_path = os.path.join(current_app.config['UPLOAD_FOLDER'], log['cover'])
        if os.path.exists(cover_path):
            os.remove(cover_path)
    logs = [item for item in logs if item.get('id') != log_id]
    write_logs(logs)
    flash('日志已删除', 'success')
    return redirect(url_for('main.home'))

# ---------- 评论接口 ----------
@log_bp.route('/<int:log_id>/comment', methods=['POST'])
def add_comment(log_id):
    text = request.form.get('comment', '').strip()
    if not text:
        flash('评论不能为空', 'error')
        return redirect(url_for('log.log_detail', log_id=log_id))

    is_author = session.get('admin_logged_in', False)
    comments = read_comments(log_id)
    comments.append({
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "text": text,
        "is_author": is_author
    })
    write_comments(log_id, comments)
    flash('评论发表成功', 'success')
    return redirect(url_for('log.log_detail', log_id=log_id))
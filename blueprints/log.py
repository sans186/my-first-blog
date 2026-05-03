import os, json, time
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort
from werkzeug.utils import secure_filename

log_bp = Blueprint('log', __name__)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def read_logs():
    with open(current_app.config['LOGS_JSON_PATH'], 'r', encoding='utf-8') as f:
        return json.load(f)

def write_logs(logs):
    with open(current_app.config['LOGS_JSON_PATH'], 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

@log_bp.route('/')
def log_list():
    return redirect(url_for('main.home'))

@log_bp.route('/new', methods=['GET', 'POST'])
def new_log():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        if not title or not content:
            flash('标题和内容不能为空', 'error')
            return render_template('new_log.html')

        cover_file = request.files.get('cover')
        cover_filename = None
        cover_position = request.form.get('cover_position', 'center')  # 新增字段
        if cover_file and cover_file.filename != '':
            if allowed_file(cover_file.filename):
                filename = secure_filename(cover_file.filename)
                timestamp = str(int(time.time()))
                cover_filename = f"{timestamp}_{filename}"
                cover_path = os.path.join(current_app.config['UPLOAD_FOLDER'], cover_filename)
                cover_file.save(cover_path)
            else:
                flash('不支持的图片格式，请上传 jpg/png/gif/webp', 'error')
                return render_template('new_log.html')

        logs = read_logs()
        new_entry = {
            "id": len(logs) + 1,
            "title": title,
            "content": content,
            "cover": cover_filename,
            "cover_position": cover_position,    # 存储裁剪位置
            "created_time": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        logs.append(new_entry)
        write_logs(logs)
        flash('日志创建成功！', 'success')
        return redirect(url_for('main.home'))

    return render_template('new_log.html')

@log_bp.route('/<int:log_id>')
def log_detail(log_id):
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        abort(404)
    return render_template('log_detail.html', log=log)

@log_bp.route('/<int:log_id>/delete', methods=['POST'])
def delete_log(log_id):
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
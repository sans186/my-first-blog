import os, json, time, re
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort, session
from werkzeug.utils import secure_filename
from bs4 import BeautifulSoup
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
import bleach as html_cleaner
import shutil

log_bp = Blueprint('log', __name__)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_DOCX_EXTENSIONS = {'docx'}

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

def extract_headings_from_html(html_text):
    """从 HTML 中提取 h1~h6 标签作为目录，生成锚点"""
    headings = []
    soup = BeautifulSoup(html_text, 'html.parser')
    for tag in soup.find_all(['h1','h2','h3','h4','h5','h6']):
        level = int(tag.name[1])
        text = tag.get_text(strip=True)
        anchor = f"heading-{len(headings)}"
        headings.append({'text': text, 'anchor': anchor, 'level': level})
    return headings

def convert_docx_to_html(filepath, upload_folder):
    """将 docx 文件转换为 HTML 字符串，保留软回车、空行，提取图片；一号字体=标题"""
    doc = Document(filepath)
    html_parts = []
    # 一号字体对应磅值：26磅
    TITLE_FONT_SIZE_PT = 26

    for para in doc.paragraphs:
        para_text_parts = []
        is_title = False
        # 判断段落是否为【一号字体】（只要有一个run是一号字体，整段当标题）
        for run in para.runs:
            # 读取run的字体大小
            try:
                if run.font.size.pt == TITLE_FONT_SIZE_PT:
                    is_title = True
            except:
                pass
            # 处理软回车
            run_text = run.text
            br_elems = run._element.findall(qn('w:br'))
            if br_elems:
                run_text += '<br>' * len(br_elems)
            para_text_parts.append(run_text)
        full_text = ''.join(para_text_parts).strip()

        # 一号字体 → 标题h2
        if is_title and full_text:
            html_parts.append(f'<h2>{full_text}</h2>')
        else:
            # 有内容 → p标签；空段落 → 保留空行
            if full_text:
                html_parts.append(f'<p>{full_text}</p>')
            else:
                html_parts.append('<p><br></p>')

    # 处理图片（不变）
    img_idx = 0
    for rel in doc.part.rels.values():
        if "image" in rel.reltype:
            img = rel.target_part
            ext = os.path.splitext(img.partname)[1].lstrip('.')
            if ext.lower() not in ('png', 'jpg', 'jpeg', 'gif', 'webp'):
                continue
            img_bytes = img.blob
            filename = f"docx_{img_idx}_{int(time.time())}.{ext}"
            filepath_img = os.path.join(upload_folder, filename)
            os.makedirs(upload_folder, exist_ok=True)
            with open(filepath_img, 'wb') as f:
                f.write(img_bytes)
            html_parts.append(f'<img src="/static/uploads/{filename}" alt="image">')
            img_idx += 1

    html = '\n'.join(html_parts)
    # 清洗HTML：保留br、p、h2等，确保空行不被删
    allowed_tags = ['h1','h2','h3','h4','h5','h6','p','br','strong','em','u','ol','ul','li','a','img']
    allowed_attrs = {'a': ['href', 'target'], 'img': ['src', 'alt', 'width', 'height']}
    clean_html = html_cleaner.clean(html, tags=allowed_tags, attributes=allowed_attrs, strip=True)
    return clean_html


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
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        if not title:
            flash('标题不能为空', 'error')
            return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])
        if category not in ('生活', '学习'):
            flash('请选择分区', 'error')
            return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

        content_html = ''
        source_docx_filename = None
        docx_file = request.files.get('docx')
        old_docx = existing_log.get('source_docx') if existing_log else None

        if docx_file and docx_file.filename != '':
            if '.' in docx_file.filename and docx_file.filename.rsplit('.',1)[1].lower() == 'docx':
                filename = secure_filename(docx_file.filename)
                timestamp = str(int(time.time()))
                source_name = f"{timestamp}_{filename}"
                docx_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'documents')
                os.makedirs(docx_dir, exist_ok=True)
                docx_path = os.path.join(docx_dir, source_name)
                docx_file.save(docx_path)
                source_docx_filename = source_name

                try:
                    content_html = convert_docx_to_html(docx_path, current_app.config['UPLOAD_FOLDER'])
                except PackageNotFoundError:
                    flash('无法读取 docx 文件，可能已损坏', 'error')
                    return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])
                except Exception as e:
                    flash(f'文档转换出错: {str(e)}', 'error')
                    return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

                if existing_log and old_docx and old_docx != source_docx_filename:
                    old_path = os.path.join(docx_dir, old_docx)
                    if os.path.exists(old_path):
                        os.remove(old_path)
            else:
                flash('只支持 .docx 格式的文件', 'error')
                return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])
        else:
            if existing_log:
                content_html = existing_log.get('content', '')
                source_docx_filename = existing_log.get('source_docx')
            else:
                flash('请上传 docx 文件', 'error')
                return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

        logs = read_logs()
        if existing_log:
            # 使用索引更新以确保数据写入
            for i, item in enumerate(logs):
                if item['id'] == existing_log['id']:
                    logs[i]['title'] = title
                    logs[i]['content'] = content_html
                    logs[i]['source_docx'] = source_docx_filename
                    logs[i]['category'] = category
                    logs[i]['updated_time'] = time.strftime("%Y-%m-%d %H:%M:%S")
                    write_logs(logs)
                    flash('日志修改成功！', 'success')
                    return redirect(url_for('log.log_detail', log_id=existing_log['id']))
            abort(500)
        else:
            new_id = max((item.get('id', 0) for item in logs), default=0) + 1
            new_entry = {
                "id": new_id,
                "title": title,
                "content": content_html,
                "source_docx": source_docx_filename,
                "category": category,
                "created_time": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            logs.append(new_entry)
            write_logs(logs)
            flash('日志创建成功！', 'success')
            return redirect(url_for('log.log_list_by_category', category=category))

    return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

@log_bp.route('/<int:log_id>')
def log_detail(log_id):
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        abort(404)
    headings = extract_headings_from_html(log.get('content', ''))
    comments = read_comments(log_id)
    comments = list(reversed(comments))
    return render_template('log_detail.html', log=log, headings=headings, comments=comments)

@log_bp.route('/<int:log_id>/delete', methods=['POST'])
@admin_required
def delete_log(log_id):
    logs = read_logs()
    log = next((item for item in logs if item.get('id') == log_id), None)
    if log is None:
        abort(404)
    if log.get('source_docx'):
        docx_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'documents', log['source_docx'])
        if os.path.exists(docx_path):
            os.remove(docx_path)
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

@log_bp.route('/category/<category>')
def log_list_by_category(category):
    if category not in ('生活', '学习'):
        abort(404)
    logs = read_logs()
    category_logs = [log for log in logs if log.get('category') == category]
    category_logs.sort(key=lambda x: x.get('created_time', ''), reverse=True)
    return render_template('log_list.html', category=category, logs=category_logs)
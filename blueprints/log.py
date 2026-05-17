import os, json, time, re
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort, session
from werkzeug.utils import secure_filename
from bs4 import BeautifulSoup
import bleach as html_cleaner
import markdown
import pygments
from pygments.lexers import get_all_lexers

log_bp = Blueprint('log', __name__)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_MD_EXTENSIONS = {'md'}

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

def allowed_image_file(filename):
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
    """从 HTML 中提取 h1 和 h2 标签作为目录，生成锚点"""
    headings = []
    soup = BeautifulSoup(html_text, 'html.parser')

    heading_tags = soup.find_all(['h1', 'h2'])
    for tag in heading_tags:
        level = int(tag.name[1])
        text = tag.get_text(strip=True)
        anchor = f"heading-{len(headings)}"
        headings.append({'text': text, 'anchor': anchor, 'level': level})

    return headings

def pygments_highlight(code, lang, classes='highlight'):
    """使用Pygments进行语法高亮"""
    if not lang or lang not in [l[0] for l in get_all_lexers()]:
        # 如果没有指定语言或语言不支持，使用text
        lang = 'text'

    try:
        lexer = get_all_lexers()[0][1]  # 默认使用第一个lexer
        for name, aliases, _ in get_all_lexers():
            if lang in aliases:
                lexer = name
                break

        formatter = pygments.formatters.HtmlFormatter(style='github', cssclass=classes)
        return pygments.highlight(code, lexer, formatter)
    except:
        # 如果高亮失败，返回原始代码
        return f'<code class="{classes}">{html.escape(code)}</code>'

def convert_md_to_html(filepath, upload_folder):
    """将 Markdown 文件转换为 HTML"""
    with open(filepath, 'r', encoding='utf-8') as f:
        md_content = f.read()

    # 转换 Markdown 到 HTML
    html = markdown.markdown(
        md_content,
        extensions=[
            'markdown.extensions.tables',
            'markdown.extensions.fenced_code',
            'markdown.extensions.toc'
        ]
    )

    # 清洗HTML，保留 Markdown 转换的所有标签
    allowed_tags = ['h1','h2','h3','h4','h5','h6','p','br','strong','em','u','ol','ul','li','a','img','code','pre','blockquote','hr','table','thead','tbody','tr','th','td','div','span']
    allowed_attrs = {
        'a': ['href', 'target'],
        'img': ['src', 'alt', 'width', 'height', 'class'],
        'code': ['class'],
        'pre': ['class'],
        'div': ['class'],
        'span': ['class']
    }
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
        source_md_filename = None
        md_file = request.files.get('md')
        old_md = existing_log.get('source_md') if existing_log else None

        # 处理图片上传
        images = request.files.getlist('images')
        uploaded_images = []

        if images:
            images_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'images')
            os.makedirs(images_dir, exist_ok=True)

            for img in images:
                if img and img.filename != '':
                    if allowed_image_file(img.filename):
                        filename = secure_filename(img.filename)
                        timestamp = str(int(time.time()))
                        unique_name = f"{timestamp}_{filename}"
                        img_path = os.path.join(images_dir, unique_name)
                        img.save(img_path)

                        # 保存相对路径用于md中的引用
                        relative_path = f"uploads/images/{unique_name}"
                        uploaded_images.append(relative_path)

        # 处理 Markdown 文件上传
        if md_file and md_file.filename != '':
            if '.' in md_file.filename and md_file.filename.rsplit('.',1)[1].lower() == 'md':
                filename = secure_filename(md_file.filename)
                timestamp = str(int(time.time()))
                source_name = f"{timestamp}_{filename}"
                md_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'markdown')
                os.makedirs(md_dir, exist_ok=True)
                md_path = os.path.join(md_dir, source_name)
                md_file.save(md_path)
                source_md_filename = source_name

                try:
                    content_html = convert_md_to_html(md_path, current_app.config['UPLOAD_FOLDER'])
                except Exception as e:
                    flash(f'Markdown 转换出错: {str(e)}', 'error')
                    return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

                if existing_log and old_md and old_md != source_md_filename:
                    old_path = os.path.join(md_dir, old_md)
                    if os.path.exists(old_path):
                        os.remove(old_path)
            else:
                flash('只支持 .md 格式的文件', 'error')
                return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])
        else:
            if existing_log:
                # 如果没有上传新的md文件，保持原有内容
                content_html = existing_log.get('content', '')
                source_md_filename = existing_log.get('source_md')

                # 如果上传了新图片，需要更新md文件中的图片引用
                if uploaded_images and existing_log.get('source_md'):
                    # 读取原始md文件
                    md_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'markdown', source_md_filename)
                    if os.path.exists(md_path):
                        with open(md_path, 'r', encoding='utf-8') as f:
                            md_content = f.read()

                        # 将md中的本地图片路径替换为上传的图片路径
                        for img_path in uploaded_images:
                            # 查找 md 中的图片引用并替换
                            md_content = re.sub(r'!\[.*?\]\(.*?/(images/.*?\.(png|jpg|jpeg|gif|webp))\)',
                                              f'![图片]({img_path})',
                                              md_content)

                        # 保存更新后的md文件
                        with open(md_path, 'w', encoding='utf-8') as f:
                            f.write(md_content)

                        # 重新转换HTML
                        try:
                            content_html = convert_md_to_html(md_path, current_app.config['UPLOAD_FOLDER'])
                        except Exception as e:
                            flash(f'更新Markdown图片引用出错: {str(e)}', 'error')
            else:
                flash('请上传 .md 文件', 'error')
                return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

        logs = read_logs()
        if existing_log:
            # 使用索引更新以确保数据写入
            for i, item in enumerate(logs):
                if item['id'] == existing_log['id']:
                    logs[i]['title'] = title
                    logs[i]['content'] = content_html
                    logs[i]['source_md'] = source_md_filename
                    logs[i]['category'] = category
                    # 保持原有的创建时间，只更新修改时间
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
                "source_md": source_md_filename,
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
    if log.get('source_md'):
        md_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'markdown', log['source_md'])
        if os.path.exists(md_path):
            os.remove(md_path)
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
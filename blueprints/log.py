import os, json, time, re
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort, session
from werkzeug.utils import secure_filename
from bs4 import BeautifulSoup
import bleach as html_cleaner
import mistune
import pygments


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

def get_pygments_css():
    """生成 Pygments 浅色主题 CSS（适配 Notion 浅色风格代码块）"""
    try:
        from pygments.formatters import HtmlFormatter
        formatter = HtmlFormatter(style='github-dark', cssclass='codehilite')
        return formatter.get_style_defs('.codehilite')
    except:
        return ''


class MistuneRenderer(mistune.HTMLRenderer):
    """自定义 Mistune 渲染器，使用 Pygments 生成代码高亮，
    输出 <div class="codehilite"><pre data-language="LANG"><code>...</code></pre></div> 结构"""
    def block_code(self, code, info=None):
        if info:
            lang = info.strip().split(None, 1)[0]
        else:
            lang = ''

        if lang:
            try:
                lexer = pygments.lexers.get_lexer_by_name(lang, stripall=True)
            except Exception:
                lexer = pygments.lexers.get_lexer_by_name('text', stripall=True)
        else:
            lexer = pygments.lexers.get_lexer_by_name('text', stripall=True)

        formatter = pygments.formatters.HtmlFormatter(style='github-dark', cssclass='codehilite')
        highlighted = pygments.highlight(code, lexer, formatter)

        if lang:
            highlighted = highlighted.replace('<pre>', f'<pre data-language="{lang.upper()}">', 1)

        return highlighted


def _preprocess_list_code_blocks(md_content):
    """预处理：自动缩进列表项内的围栏代码块。

    标准 Markdown 要求列表内的围栏代码块额外缩进 4 个空格才能被解析，
    但用户通常直接写 ```。此函数检测列表上下文中的围栏代码块并自动缩进，
    使 markdown 库能正确将其解析为列表项的子元素。
    """
    lines = md_content.split('\n')
    result = []
    in_list = False   # 当前是否在列表上下文中（上一个非空行是列表项）
    in_fence = False  # 当前是否在围栏代码块内部

    for line in lines:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())

        # 围栏代码块内部：缩进所有行，直到遇到结束围栏
        if in_fence:
            if stripped.startswith('```'):
                result.append('    ```')
                in_fence = False
            else:
                result.append('    ' + line)
            continue

        # 判断是否为列表项标记（-、*、+、1. 等）
        is_list_marker = bool(re.match(r'^(\s{0,3})([-*+]|\d+\.)\s', line))

        if is_list_marker:
            in_list = True
            result.append(line)
            continue

        # 空行结束列表上下文
        if stripped == '':
            in_list = False
            result.append(line)
            continue

        # 非空非列表行：如果在列表上下文中且是围栏代码块开头，则缩进
        if in_list and stripped.startswith('```') and indent < 4:
            result.append('    ' + line)
            in_fence = True
            continue

        # 其他非列表内容结束列表上下文
        in_list = False
        result.append(line)

    return '\n'.join(result)


def convert_md_to_html(filepath, upload_folder):
    """将 Markdown 文件转换为 Notion 风格的 HTML（Mistune 渲染引擎）"""
    with open(filepath, 'r', encoding='utf-8') as f:
        md_content = f.read()

    # 预处理：修复列表内的围栏代码块（自动缩进）
    md_content = _preprocess_list_code_blocks(md_content)

    # 创建 Mistune 解析器，启用 GFM 风格插件
    _markdown_parser = mistune.create_markdown(
        renderer=MistuneRenderer(),
        plugins=['strikethrough', 'footnotes', 'table', 'task_lists']
    )

    html = _markdown_parser(md_content)

    # 后处理：为未高亮代码块（无 codehilite 包裹的 <pre>）添加 data-language
    soup = BeautifulSoup(html, 'html.parser')
    for pre in soup.find_all('pre'):
        if not pre.get('data-language'):
            code = pre.find('code')
            if code and code.get('class'):
                for cls in code.get('class'):
                    if cls.startswith('language-'):
                        pre['data-language'] = cls.replace('language-', '').upper()
                        break

    # 清洗 HTML（包含 task_lists 的 <input> 标签）
    allowed_tags = [
        'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'br', 'strong', 'em', 'u',
        'ol', 'ul', 'li', 'a', 'img', 'code', 'pre', 'blockquote', 'hr',
        'table', 'thead', 'tbody', 'tr', 'th', 'td', 'div', 'span', 'dl', 'dt', 'dd',
        'input'
    ]
    allowed_attrs = {
        'a': ['href', 'target'],
        'img': ['src', 'alt', 'width', 'height', 'class'],
        'code': ['class'],
        'pre': ['class', 'data-language'],
        'div': ['class'],
        'span': ['class'],
        'input': ['checked', 'disabled', 'type'],
    }
    clean_html = html_cleaner.clean(str(soup), tags=allowed_tags, attributes=allowed_attrs, strip=True)
    return clean_html


def replace_md_image_paths(md_content, uploaded_images):
    """将 Markdown 中的本地图片引用替换为上传后的路径"""
    for img_rel_path in uploaded_images:
        img_filename = os.path.basename(img_rel_path)
        # 提取原始文件名（移除时间戳前缀）
        match = re.match(r'\d+_(.+)$', img_filename)
        if match:
            original_name = match.group(1)
        else:
            original_name = img_filename
        # 转义特殊字符
        escaped_name = re.escape(original_name)
        img_url = f'/static/logs/{img_rel_path}'
        # 替换 ![](filename) ![](path/filename) ![alt](filename) 等模式
        md_content = re.sub(
            r'!\[(.*?)\]\([^)]*' + escaped_name + r'\)',
            f'![\\1]({img_url})',
            md_content
        )
    return md_content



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
        source_md_filename = existing_log.get('source_md') if existing_log else None
        md_file = request.files.get('md')
        old_md = existing_log.get('source_md') if existing_log else None

        # ---------- 处理图片上传 ----------
        images = request.files.getlist('images')
        uploaded_images = []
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
                    relative_path = f"uploads/images/{unique_name}"
                    uploaded_images.append(relative_path)

        # ---------- 处理 Markdown 文件上传/更新 ----------
        md_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'markdown')
        os.makedirs(md_dir, exist_ok=True)

        md_was_uploaded = md_file and md_file.filename != ''

        if md_was_uploaded:
            # 验证是 .md 文件
            if '.' not in md_file.filename or md_file.filename.rsplit('.', 1)[1].lower() != 'md':
                flash('只支持 .md 格式的文件', 'error')
                return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

            # 保存上传的 .md 文件
            filename = secure_filename(md_file.filename)
            timestamp = str(int(time.time()))
            source_name = f"{timestamp}_{filename}"
            md_path = os.path.join(md_dir, source_name)
            md_file.save(md_path)
            source_md_filename = source_name

            # 如果有图片一起上传，先替换 md 中的图片路径
            if uploaded_images:
                with open(md_path, 'r', encoding='utf-8') as f:
                    md_content = f.read()
                md_content = replace_md_image_paths(md_content, uploaded_images)
                with open(md_path, 'w', encoding='utf-8') as f:
                    f.write(md_content)

            # 转换为 HTML
            try:
                content_html = convert_md_to_html(md_path, current_app.config['UPLOAD_FOLDER'])
            except Exception as e:
                flash(f'Markdown 转换出错: {str(e)}', 'error')
                return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

            # 删除旧的 md 文件
            if existing_log and old_md and old_md != source_md_filename:
                old_path = os.path.join(md_dir, old_md)
                if os.path.exists(old_path):
                    os.remove(old_path)

        elif existing_log:
            # 没有上传新的 md 文件：保持原有内容
            content_html = existing_log.get('content', '')
            source_md_filename = existing_log.get('source_md')

            # 如果上传了新图片，更新现有 md 文件中的图片引用并重新转换
            if uploaded_images and existing_log.get('source_md'):
                md_path = os.path.join(md_dir, source_md_filename)
                if os.path.exists(md_path):
                    with open(md_path, 'r', encoding='utf-8') as f:
                        md_content = f.read()
                    md_content = replace_md_image_paths(md_content, uploaded_images)
                    with open(md_path, 'w', encoding='utf-8') as f:
                        f.write(md_content)
                    try:
                        content_html = convert_md_to_html(md_path, current_app.config['UPLOAD_FOLDER'])
                    except Exception as e:
                        flash(f'更新 Markdown 图片引用出错: {str(e)}', 'error')
        else:
            flash('请上传 .md 文件', 'error')
            return render_template('log_editor.html', log=existing_log, categories=['生活','学习'])

        # ---------- 保存日志到 logs.json ----------
        logs = read_logs()
        if existing_log:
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
    pygments_css = get_pygments_css()
    from app import load_site_config
    site_config = load_site_config()
    log_theme = site_config.get('log_theme', 'dark')
    return render_template('log_detail.html', log=log, headings=headings, comments=comments, pygments_css=pygments_css, log_theme=log_theme)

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

@log_bp.route('/<int:log_id>/comment/<int:comment_idx>/delete', methods=['POST'])
@admin_required
def delete_comment(log_id, comment_idx):
    comments = read_comments(log_id)
    if 0 <= comment_idx < len(comments):
        comments.pop(comment_idx)
        write_comments(log_id, comments)
        flash('评论已删除', 'success')
    else:
        flash('评论不存在', 'error')
    # 从哪个页面来的就回到哪里
    referer = request.referrer or url_for('log.log_detail', log_id=log_id)
    return redirect(referer)

@log_bp.route('/category/<category>')
def log_list_by_category(category):
    if category not in ('生活', '学习'):
        abort(404)
    logs = read_logs()
    category_logs = [log for log in logs if log.get('category') == category]
    category_logs.sort(key=lambda x: x.get('created_time', ''), reverse=True)
    return render_template('log_list.html', category=category, logs=category_logs)
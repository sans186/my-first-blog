import os, json
from flask import Flask, send_from_directory   # 把 send_from_directory 也提前引入
from config import Config

def load_site_config():
    config_path = os.path.join(os.path.dirname(__file__), 'data', 'site_config.json')
    if not os.path.exists(config_path):
        return {"main_bg": "images/main.png", "secondary_bgs": [], "about_text": ""}
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    main_bg = config.get('main_bg', 'main.png')
    if '/' not in main_bg:
        if os.path.exists(os.path.join(static_dir, 'images', main_bg)):
            config['main_bg'] = 'images/' + main_bg
        elif os.path.exists(os.path.join(static_dir, 'videos', main_bg)):
            config['main_bg'] = 'videos/' + main_bg
        else:
            config['main_bg'] = 'images/main.png'

    secondary = config.get('secondary_bgs', [])
    new_sec = []
    for s in secondary:
        if '/' in s:
            new_sec.append(s)
        else:
            if os.path.exists(os.path.join(static_dir, 'images', s)):
                new_sec.append('images/' + s)
            elif os.path.exists(os.path.join(static_dir, 'videos', s)):
                new_sec.append('videos/' + s)
    config['secondary_bgs'] = new_sec
    return config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    logs_path = app.config['LOGS_JSON_PATH']
    if not os.path.exists(logs_path):
        with open(logs_path, 'w', encoding='utf-8') as f:
            json.dump([], f)

    @app.context_processor
    def inject_site_config():
        config = load_site_config()
        return dict(
            main_background=config.get('main_bg', 'images/main.png'),
            secondary_backgrounds=config.get('secondary_bgs', []),
            about_text=config.get('about_text', ''),
            log_theme=config.get('log_theme', 'dark'),
            effects_config=config.get('effects', {
                "meteor": True, "sakura": True, "rain": False, "snow": False
            })
        )

    from blueprints.main import main_bp
    from blueprints.anime import anime_bp
    from blueprints.log import log_bp
    from blueprints.about import about_bp
    from blueprints.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(anime_bp, url_prefix='/anime')
    app.register_blueprint(log_bp, url_prefix='/log')
    app.register_blueprint(about_bp)
    app.register_blueprint(admin_bp)

    # ---------- 本地开发专用：提供 info_container_hd 文件 ----------
    # ---------- 本地开发专用：提供 info_container_hd 文件 ----------
    @app.route('/info_container_hd/<path:filename>')
    def serve_info_container_hd(filename):
        hd_dir = os.path.join(app.root_path, 'info_container_hd')
        return send_from_directory(hd_dir, filename)

    @app.route('/anime_data/<path:filename>')
    def serve_anime_data(filename):
        hd_dir = os.path.join(app.root_path, 'info_container_hd')
        return send_from_directory(hd_dir, filename)

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
import os, json
from flask import Flask
from config import Config

def load_site_config():
    config_path = os.path.join(os.path.dirname(__file__), 'data', 'site_config.json')
    if not os.path.exists(config_path):
        return {"main_bg": "images/main.png", "secondary_bgs": [], "about_text": ""}
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    # 兼容旧格式：转换纯文件名为带目录的路径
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
            # 不存在的丢弃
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

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
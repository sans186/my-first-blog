import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-change-in-prod'
    # 统一使用下划线，与您的实际目录名一致
    ANIME_DATA_PATH = os.environ.get('ANIME_DATA_PATH') or os.path.join(os.path.dirname(__file__), 'info_container_hd')
    LOGS_JSON_PATH = os.path.join(os.path.dirname(__file__), 'logs', 'logs.json')
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'logs', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ANIMES_PER_PAGE = 12
import os
from datetime import timedelta


class Config:
    # 应用基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    TEMPLATES_AUTO_RELOAD = True
    
    # JWT配置
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-here'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
    JWT_TOKEN_LOCATION = ['headers', 'cookies']
    JWT_COOKIE_SECURE = os.environ.get('JWT_COOKIE_SECURE', 'false').lower() == 'true'
    JWT_COOKIE_CSRF_PROTECT = False  # 禁用JWT的CSRF保护，使用Flask-WTF的CSRF保护
    JWT_ACCESS_COOKIE_PATH = '/'
    JWT_REFRESH_COOKIE_PATH = '/'
    JWT_ACCESS_COOKIE_NAME = 'access_token_cookie'
    JWT_REFRESH_COOKIE_NAME = 'refresh_token_cookie'
    JWT_COOKIE_SAMESITE = os.environ.get('JWT_COOKIE_SAMESITE', 'Lax')  # 改为Lax以便更容易使用
    JWT_CSRF_IN_COOKIES = False
    
    # MySQL数据库配置
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or '121.43.136.162'
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT') or 3310)
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'rpa_user'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or 'Yzk3NT@#%asd14598'
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'ysy-rpa-database'
    MYSQL_CHARSET = 'utf8mb4'
    MYSQL_AUTOCOMMIT = True

    # 文件上传配置
    UPLOAD_BASE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    IMAGE_FOLDER = os.path.join(UPLOAD_BASE_PATH, 'images')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    API_KEY = os.getenv('API_KEY', 'default_api_key')

    # 业务类型文件夹映射
    BUSINESS_TYPE_FOLDERS = {
        'comment_retention': 'comment_retention',
        'user_analysis': 'user_analysis',
        'content_audit': 'content_audit',
        'operation_report': 'operation_report',
        'marketing_data': 'marketing_data',
        'video_audit': 'video_audit',
        'live_audit': 'live_audit',
        'task': 'task_attachments'
    }

    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()
    LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', 'app.log')

    # 公司Logo配置
    COMPANY_NAME = os.environ.get('COMPANY_NAME', '智能化系统')
    COMPANY_LOGO = os.environ.get('COMPANY_LOGO', '/static/images/yishouyou.jpg')  # 公司图标
    VERSION = os.environ.get('VERSION', 'v1.0.0')

    # 连接池配置
    DB_POOL_MAX_IDLE_TIME = 300
    DB_CONNECTION_TIMEOUT = 10
    DB_READ_TIMEOUT = 30
    DB_WRITE_TIMEOUT = 30

    @classmethod
    def ensure_directories(cls):
        """确保必要的目录存在"""
        os.makedirs(cls.UPLOAD_BASE_PATH, exist_ok=True)
        os.makedirs(cls.IMAGE_FOLDER, exist_ok=True)
        os.makedirs(os.path.dirname(cls.LOG_FILE), exist_ok=True)
        for folder in cls.BUSINESS_TYPE_FOLDERS.values():
            os.makedirs(os.path.join(cls.UPLOAD_BASE_PATH, folder), exist_ok=True)
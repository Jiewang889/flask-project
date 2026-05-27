from flask import Flask, jsonify, redirect, url_for, request, send_from_directory
from flask_wtf.csrf import CSRFProtect
from config import Config
import pymysql
import logging
import atexit
from app.models import MySQLBase
import threading
import time
import os
from flask_jwt_extended import JWTManager
from app.logger import setup_logger, get_logger
from app.middleware import register_middlewares

logger = get_logger()
csrf = CSRFProtect()


def setup_logging(app):
    """配置日志记录"""
    log_level = getattr(logging, app.config['LOG_LEVEL'], logging.INFO)
    setup_logger(app, log_level, app.config['LOG_FILE'])


def start_connection_cleanup_task():
    """启动连接清理定时任务"""

    def cleanup_task():
        while True:
            time.sleep(300)  # 每5分钟清理一次
            MySQLBase.cleanup_connections()

    thread = threading.Thread(target=cleanup_task, daemon=True)
    thread.start()


def create_app(config_class=Config):
    app_dir = os.path.dirname(os.path.abspath(__file__))
    template_dir = os.path.join(app_dir, 'templates')
    static_dir = os.path.join(app_dir, 'static')
    
    app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
    app.config.from_object(config_class)

    # 确保必要目录存在
    config_class.ensure_directories()
    
    # 配置日志
    setup_logging(app)

    # 注册清理函数
    @atexit.register
    def cleanup_database_connections():
        """应用退出时清理所有数据库连接"""
        MySQLBase.cleanup_connections(max_idle_time=0)
        logger.info("数据库连接清理完成")

    # 尝试初始化MySQL连接
    app.mysql = None
    app.config['DATABASE_AVAILABLE'] = False

    try:
        app.mysql = pymysql.connect(
            host=app.config['MYSQL_HOST'],
            port=app.config['MYSQL_PORT'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB'],
            charset=app.config['MYSQL_CHARSET'],
            autocommit=app.config['MYSQL_AUTOCOMMIT'],
            connect_timeout=10,
            read_timeout=30,
            write_timeout=30
        )

        # 测试连接
        app.mysql.ping(reconnect=True)
        app.config['DATABASE_AVAILABLE'] = True
        logger.info("MySQL数据库连接成功")

    except pymysql.err.OperationalError as e:
        logger.warning(f"MySQL数据库连接失败: {e}，将使用模拟数据")
    except Exception as e:
        logger.error(f"初始化数据库连接时发生未知错误: {e}")

    # 初始化CSRF保护
    csrf.init_app(app)

    # 初始化JWT
    jwt = JWTManager(app)
    
    # 注册中间件
    register_middlewares(app)
    
    # JWT错误处理
    def handle_auth_error(message):
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"认证失败 - 消息: {message}, 路径: {request.path}, 方法: {request.method}")
        
        # 判断是否为API请求（包括JSON请求、任务相关请求等）
        is_api_request = request.path.startswith('/api/') or \
                        request.path.startswith('/auth/me') or \
                        request.path.startswith('/tasks') or \
                        request.method in ['PUT', 'DELETE', 'POST'] or \
                        (request.content_type and 'application/json' in request.content_type) or \
                        (request.content_type and 'multipart/form-data' in request.content_type)
        
        if is_api_request:
            return jsonify({'code': 401, 'message': message}), 401
        else:
            return redirect(url_for('auth.login'))
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return handle_auth_error('登录已过期，请重新登录')
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error_string):
        return handle_auth_error('无效的登录凭证')
    
    @jwt.unauthorized_loader
    def unauthorized_callback(error_string):
        return handle_auth_error('请先登录')
    
    # 添加模板全局变量和函数
    @app.context_processor
    def inject_company_info():
        from app.models_task import Task
        from app.utils import get_menu_data
        from flask import request
        from flask_jwt_extended import decode_token
        
        user_id = None
        try:
            # 尝试从请求中获取token并解析用户ID
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
                decoded = decode_token(token)
                user_id = decoded.get('sub')
            else:
                # 尝试从cookie获取token
                token = request.cookies.get('token')
                if token:
                    decoded = decode_token(token)
                    user_id = decoded.get('sub')
        except:
            user_id = None
        
        return dict(
            company_name=app.config.get('COMPANY_NAME'),
            company_logo=app.config.get('COMPANY_LOGO'),
            version=app.config.get('VERSION', 'v1.0.0'),
            get_status_text=Task.get_status_text,
            get_status_class=Task.get_status_class,
            get_priority_text=Task.get_priority_text,
            get_priority_class=Task.get_priority_class,
            menu_data=get_menu_data(user_id)
        )
    
    # 注册蓝图
    from app.routes import bp
    from app.routes_live import bp_live
    from app.routes_recycling import bp_recycling
    from app.routes_auth import auth_bp
    from app.routes_applicant import applicant_bp
    from app.routes_task import task_bp
    from app.routes_permission import permission_bp
    from app.routes_bug import bug_bp
    from app.routes_bug_tag import bug_tag_bp
    from app.routes_comment import comment_bp
    from app.routes_improvement import improvement_bp
    from app.routes_search import search_bp
    from app.routes_audit import audit_bp
    from app.routes_notification import notification_bp
    # 将 improvement_bp 提前注册，确保路由优先匹配
    app.register_blueprint(improvement_bp, url_prefix='')
    app.register_blueprint(bp)
    app.register_blueprint(bp_live)
    app.register_blueprint(bp_recycling, url_prefix='/recycling')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(applicant_bp, url_prefix='/applicant')
    app.register_blueprint(task_bp, url_prefix='')
    app.register_blueprint(permission_bp, url_prefix='/permission')
    app.register_blueprint(bug_bp, url_prefix='')
    app.register_blueprint(bug_tag_bp, url_prefix='')
    app.register_blueprint(comment_bp, url_prefix='')
    app.register_blueprint(search_bp, url_prefix='')
    app.register_blueprint(audit_bp, url_prefix='')
    app.register_blueprint(notification_bp, url_prefix='')

    # 禁用登录路由和任务路由的CSRF保护（这些路由使用JWT认证，不需要CSRF）
    try:
        login_view = app.view_functions.get('auth.login')
        if login_view:
            csrf.exempt(login_view)
            logger.info("已禁用登录路由的CSRF保护")
        
        # 禁用任务相关路由的CSRF保护
        task_routes = [
            'task.create_task', 
            'task.update_task', 
            'task.accept_task',
            'task.complete_task',
            'task.cancel_task',
            'task.reject_task',
            'task.upload_task_attachment'
        ]
        for route_name in task_routes:
            route_view = app.view_functions.get(route_name)
            if route_view:
                csrf.exempt(route_view)
        logger.info("已禁用任务路由的CSRF保护")
    except Exception as e:
        logger.warning(f"无法禁用CSRF保护: {e}")

    # 上传文件静态服务
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        """提供上传文件的静态服务"""
        uploads_dir = os.path.join(app_dir, '..', 'uploads')
        return send_from_directory(uploads_dir, filename)

    # 应用上下文处理 - 简化版本
    @app.teardown_appcontext
    def close_database_connections(exception):
        """请求结束时清理数据库连接"""
        try:
            # 关闭当前线程的数据库连接
            from app.models_auth import close_thread_db
            close_thread_db()
        except Exception as e:
            logger.error(f"清理数据库连接时发生错误: {e}")

    # 注册连接清理函数
    @app.teardown_appcontext
    def cleanup_on_teardown(exception):
        """请求结束时清理数据库连接"""
        from app.db_manager import cleanup_db_connections
        try:
            cleanup_db_connections()
        except Exception as e:
            logger.error(f"清理数据库连接时发生错误: {e}")

    # 启动连接清理任务
    if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        start_connection_cleanup_task()
    
    return app
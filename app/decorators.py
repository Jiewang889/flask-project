"""
公共装饰器模块
提供统一的装饰器定义，消除代码重复
"""
from functools import wraps
from flask_jwt_extended import jwt_required
from flask import request, jsonify
from app.logger import log_error, log_info


def login_required(f):
    """
    登录验证装饰器
    要求用户必须已登录才能访问装饰的路由
    
    使用示例：
        @bp.route('/protected')
        @login_required
        def protected_route():
            return "只有登录用户能看到"
    """
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


def api_key_required(f):
    """
    API密钥验证装饰器
    要求请求中包含有效的API密钥
    
    使用示例：
        @bp.route('/api/protected')
        @api_key_required
        def protected_api():
            return jsonify({"message": "API key valid"})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from flask import current_app
        
        api_key = request.headers.get('X-API-KEY') or request.args.get('api_key')
        expected_key = current_app.config.get('API_KEY')
        
        if api_key != expected_key:
            log_error(f"API密钥验证失败: 无效的API密钥", 
                      client_ip=request.remote_addr,
                      path=request.path)
            return jsonify({"error": "Unauthorized", "message": "无效的API密钥"}), 401
        
        return f(*args, **kwargs)
    return decorated_function


def json_required(f):
    """
    JSON请求验证装饰器
    要求请求必须包含有效的JSON数据
    
    使用示例：
        @bp.route('/api/data', methods=['POST'])
        @json_required
        def handle_json():
            data = request.get_json()
            return jsonify({"received": data})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            log_warning(f"JSON请求验证失败: 请求不是JSON格式",
                       path=request.path,
                       content_type=request.content_type)
            return jsonify({"error": "Bad Request", "message": "请求必须是JSON格式"}), 400
        
        data = request.get_json()
        if data is None:
            log_warning(f"JSON请求验证失败: JSON数据为空",
                       path=request.path)
            return jsonify({"error": "Bad Request", "message": "JSON数据不能为空"}), 400
        
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    管理员权限验证装饰器
    要求用户必须是管理员才能访问装饰的路由
    
    使用示例：
        @bp.route('/admin/dashboard')
        @login_required
        @admin_required
        def admin_dashboard():
            return "只有管理员能看到"
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from flask_jwt_extended import get_jwt_identity
        from app.models_auth import UserRole
        
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Unauthorized", "message": "请先登录"}), 401
        
        roles = UserRole.get_user_roles(user_id)
        is_admin = any(role.get('name') in ['admin', 'super_admin'] for role in roles)
        
        if not is_admin:
            log_error(f"管理员权限验证失败: 用户 {user_id} 没有管理员权限",
                     path=request.path)
            return jsonify({"error": "Forbidden", "message": "没有管理员权限"}), 403
        
        return f(*args, **kwargs)
    return decorated_function


def log_request(f):
    """
    请求日志装饰器
    记录请求的基本信息
    
    使用示例：
        @bp.route('/api/action')
        @log_request
        def api_action():
            return jsonify({"status": "success"})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        log_info(f"请求开始: {request.method} {request.path}",
                client_ip=request.remote_addr,
                user_agent=request.user_agent.string[:200] if request.user_agent else None)
        
        try:
            response = f(*args, **kwargs)
            log_info(f"请求完成: {request.method} {request.path} - {response.status_code if response else 'N/A'}")
            return response
        except Exception as e:
            log_error(f"请求异常: {request.method} {request.path} - {str(e)}", exc_info=True)
            raise
    return decorated_function
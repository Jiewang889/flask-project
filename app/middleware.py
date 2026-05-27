"""
中间件模块
提供统一的错误处理和请求处理中间件
"""
from flask import jsonify, request
from app.logger import log_error, log_info, log_warning
import traceback
import sys


CSRF_EXEMPT_ROUTES = ['/auth/login']


def is_csrf_exempt_route():
    """检查当前路由是否应该排除CSRF保护"""
    return request.path in CSRF_EXEMPT_ROUTES


def register_error_handlers(app):
    """
    注册统一的错误处理器
    
    Args:
        app: Flask应用实例
    """
    
    @app.errorhandler(400)
    def bad_request(error):
        """处理400错误 - 请求参数错误"""
        error_str = str(error)
        
        if 'CSRF' in error_str and is_csrf_exempt_route():
            log_warning(f"CSRF错误（已排除登录路由）: {request.path}")
            from flask import make_response
            from werkzeug.http import HTTP_STATUS_CODES
            response = make_response(jsonify({
                'code': 400,
                'message': 'CSRF保护已禁用此路由'
            }), 400)
            return response
        
        log_warning(f"400 Bad Request: {request.path} - {error}")
        return jsonify({
            'code': 400,
            'message': '请求参数错误',
            'error': str(error)
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        """处理401错误 - 未授权"""
        log_warning(f"401 Unauthorized: {request.path} - {error}")
        
        is_api_request = request.path.startswith('/api/') or \
                        (request.content_type and 'application/json' in request.content_type)
        
        if is_api_request:
            return jsonify({
                'code': 401,
                'message': '未授权，请先登录'
            }), 401
        else:
            from flask import redirect, url_for
            return redirect(url_for('auth.login'))
    
    @app.errorhandler(403)
    def forbidden(error):
        """处理403错误 - 禁止访问"""
        log_warning(f"403 Forbidden: {request.path} - {error}")
        
        is_api_request = request.path.startswith('/api/') or \
                        (request.content_type and 'application/json' in request.content_type)
        
        if is_api_request:
            return jsonify({
                'code': 403,
                'message': '禁止访问，权限不足'
            }), 403
        else:
            from flask import redirect, url_for
            return redirect(url_for('main.dashboard'))
    
    @app.errorhandler(404)
    def not_found(error):
        """处理404错误 - 页面未找到"""
        log_warning(f"404 Not Found: {request.path} - {error}")
        
        is_api_request = request.path.startswith('/api/') or \
                        (request.content_type and 'application/json' in request.content_type)
        
        if is_api_request:
            return jsonify({
                'code': 404,
                'message': '资源未找到'
            }), 404
        else:
            from flask import redirect, url_for
            return redirect(url_for('main.dashboard'))
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        """处理405错误 - 方法不允许"""
        log_warning(f"405 Method Not Allowed: {request.method} {request.path}")
        return jsonify({
            'code': 405,
            'message': f'{request.method} 方法不允许访问此资源'
        }), 405
    
    @app.errorhandler(500)
    def internal_server_error(error):
        """处理500错误 - 服务器内部错误"""
        log_error(f"500 Internal Server Error: {request.path} - {error}", exc_info=True)
        
        is_api_request = request.path.startswith('/api/') or \
                        (request.content_type and 'application/json' in request.content_type)
        
        if is_api_request:
            return jsonify({
                'code': 500,
                'message': '服务器内部错误，请稍后重试'
            }), 500
        else:
            from flask import render_template
            return render_template('500.html', error=error), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        """处理所有未捕获的异常"""
        log_error(f"未捕获异常: {request.path} - {type(error).__name__}: {error}", exc_info=True)
        
        is_api_request = request.path.startswith('/api/') or \
                        (request.content_type and 'application/json' in request.content_type)
        
        if is_api_request:
            return jsonify({
                'code': 500,
                'message': '服务器内部错误，请联系管理员',
                'error': str(error) if app.debug else None
            }), 500
        else:
            from flask import render_template
            return render_template('error.html', error=error), 500


def log_request_middleware(app):
    """
    请求日志中间件
    记录所有请求的基本信息
    
    Args:
        app: Flask应用实例
    """
    @app.before_request
    def log_request_info():
        """请求处理前记录信息"""
        log_info(f"请求开始: {request.method} {request.path}",
                client_ip=request.remote_addr,
                user_agent=request.user_agent.string[:200] if request.user_agent else None)
    
    @app.after_request
    def log_response_info(response):
        """请求处理后记录信息"""
        log_info(f"请求完成: {request.method} {request.path} - {response.status_code}")
        return response


def security_headers_middleware(app):
    """
    安全头部中间件
    添加安全相关的HTTP响应头
    
    Args:
        app: Flask应用实例
    """
    @app.after_request
    def add_security_headers(response):
        # X-Content-Type-Options: 防止MIME类型嗅探
        response.headers['X-Content-Type-Options'] = 'nosniff'
        
        # X-Frame-Options: 防止点击劫持
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        
        # X-XSS-Protection: 启用XSS保护
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer-Policy: 控制referrer信息
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Content-Security-Policy: 内容安全策略（可根据需要调整）
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; font-src 'self' https://cdnjs.cloudflare.com"
        
        return response


def register_middlewares(app):
    """
    注册所有中间件
    
    Args:
        app: Flask应用实例
    """
    register_error_handlers(app)
    log_request_middleware(app)
    security_headers_middleware(app)
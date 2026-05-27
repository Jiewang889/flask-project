from flask import Blueprint, render_template, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
from app.models_audit import AuditLog
from app.utils import get_menu_data

audit_bp = Blueprint('audit', __name__)


def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@audit_bp.route('/audit/logs', methods=['GET'])
@login_required
def get_audit_logs():
    """获取审计日志列表"""
    user_id = get_jwt_identity()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    module = request.args.get('module')
    action = request.args.get('action')
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    
    logs, total = AuditLog.get_all(
        page=page,
        per_page=per_page,
        module=module,
        action=action,
        start_time=start_time,
        end_time=end_time
    )
    
    summary = AuditLog.get_summary()
    menu_data = get_menu_data(user_id)
    
    actions = [
        {'value': 'create', 'label': '创建'},
        {'value': 'update', 'label': '修改'},
        {'value': 'delete', 'label': '删除'},
        {'value': 'view', 'label': '查看'},
        {'value': 'login', 'label': '登录'},
        {'value': 'logout', 'label': '退出'}
    ]
    
    modules = [
        {'value': 'task', 'label': '任务工单'},
        {'value': 'bug', 'label': 'Bug管理'},
        {'value': 'improvement', 'label': '改进建议'},
        {'value': 'comment', 'label': '评论'},
        {'value': 'user', 'label': '用户管理'},
        {'value': 'dept', 'label': '部门管理'}
    ]
    
    return render_template('audit/audit_logs.html',
                           logs=logs,
                           total=total,
                           page=page,
                           per_page=per_page,
                           module=module,
                           action=action,
                           start_time=start_time,
                           end_time=end_time,
                           summary=summary,
                           actions=actions,
                           modules=modules,
                           menu_data=menu_data)


@audit_bp.route('/api/audit/logs', methods=['GET'])
@login_required
def api_audit_logs():
    """API获取审计日志"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    module = request.args.get('module')
    action = request.args.get('action')
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    
    logs, total = AuditLog.get_all(
        page=page,
        per_page=per_page,
        module=module,
        action=action,
        start_time=start_time,
        end_time=end_time
    )
    
    return jsonify({
        'success': True,
        'data': logs,
        'total': total,
        'page': page,
        'per_page': per_page
    })


@audit_bp.route('/api/audit/summary', methods=['GET'])
@login_required
def api_audit_summary():
    """API获取审计日志统计"""
    summary = AuditLog.get_summary()
    return jsonify({
        'success': True,
        'data': summary
    })
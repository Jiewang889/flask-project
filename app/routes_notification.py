from flask import Blueprint, render_template, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
from app.models_notification import Notification
from app.utils import get_menu_data

notification_bp = Blueprint('notification', __name__)


def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@notification_bp.route('/notifications', methods=['GET'])
@login_required
def get_notifications():
    """获取通知列表"""
    user_id = get_jwt_identity()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    notifications, total, unread_count = Notification.get_by_user(user_id, page, per_page)
    menu_data = get_menu_data(user_id)
    
    return render_template('notification/notifications.html',
                           notifications=notifications,
                           total=total,
                           page=page,
                           per_page=per_page,
                           unread_count=unread_count,
                           menu_data=menu_data)


@notification_bp.route('/api/notifications', methods=['GET'])
@login_required
def api_notifications():
    """API获取通知列表"""
    user_id = get_jwt_identity()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    notifications, total, unread_count = Notification.get_by_user(user_id, page, per_page)
    
    return jsonify({
        'success': True,
        'data': notifications,
        'total': total,
        'unread_count': unread_count,
        'page': page,
        'per_page': per_page
    })


@notification_bp.route('/api/notifications/unread', methods=['GET'])
@login_required
def api_unread_count():
    """API获取未读通知数量"""
    user_id = get_jwt_identity()
    count = Notification.get_unread_count(user_id)
    
    return jsonify({
        'success': True,
        'data': count
    })


@notification_bp.route('/api/notifications/<int:notification_id>/read', methods=['POST'])
@login_required
def mark_as_read(notification_id):
    """标记通知为已读"""
    Notification.mark_as_read(notification_id)
    
    return jsonify({
        'success': True,
        'message': '已标记为已读'
    })


@notification_bp.route('/api/notifications/read-all', methods=['POST'])
@login_required
def mark_all_as_read():
    """标记所有通知为已读"""
    user_id = get_jwt_identity()
    Notification.mark_all_as_read(user_id)
    
    return jsonify({
        'success': True,
        'message': '已全部标记为已读'
    })


@notification_bp.route('/api/notifications/<int:notification_id>', methods=['DELETE'])
@login_required
def delete_notification(notification_id):
    """删除通知"""
    Notification.delete(notification_id)
    
    return jsonify({
        'success': True,
        'message': '已删除'
    })
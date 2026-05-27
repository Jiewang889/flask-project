"""
任务评论路由
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps

from app.models_comment import Comment

comment_bp = Blueprint('comment', __name__)


def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@comment_bp.route('/tasks/<int:task_id>/comments', methods=['GET'])
@login_required
def get_task_comments(task_id):
    """获取任务的评论列表"""
    page = int(request.args.get('page', 1))
    comments, total = Comment.get_by_task(task_id, page=page)
    return jsonify({'code': 0, 'data': comments, 'total': total})


@comment_bp.route('/tasks/<int:task_id>/comments', methods=['POST'])
@login_required
def add_comment(task_id):
    """添加评论"""
    user_id = get_jwt_identity()
    data = request.get_json()
    content = data.get('content')
    reply_to = data.get('reply_to')
    
    if not content or not content.strip():
        return jsonify({'code': 400, 'message': '评论内容不能为空'}), 400
    
    try:
        comment_id = Comment.create(task_id, user_id, content.strip(), reply_to)
        return jsonify({'code': 0, 'message': '评论成功', 'data': {'comment_id': comment_id}})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'评论失败: {str(e)}'}), 500


@comment_bp.route('/comments/<int:comment_id>', methods=['GET'])
@login_required
def get_comment(comment_id):
    """获取单个评论"""
    comment = Comment.get_by_id(comment_id)
    if not comment:
        return jsonify({'code': 404, 'message': '评论不存在'}), 404
    return jsonify({'code': 0, 'data': comment})


@comment_bp.route('/comments/<int:comment_id>', methods=['PUT'])
@login_required
def update_comment(comment_id):
    """更新评论"""
    comment = Comment.get_by_id(comment_id)
    if not comment:
        return jsonify({'code': 404, 'message': '评论不存在'}), 404
    
    user_id = get_jwt_identity()
    if comment['user_id'] != user_id:
        return jsonify({'code': 403, 'message': '无权修改此评论'}), 403
    
    data = request.get_json()
    content = data.get('content')
    
    if not content or not content.strip():
        return jsonify({'code': 400, 'message': '评论内容不能为空'}), 400
    
    try:
        Comment.update(comment_id, content.strip())
        return jsonify({'code': 0, 'message': '更新成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'更新失败: {str(e)}'}), 500


@comment_bp.route('/comments/<int:comment_id>', methods=['DELETE'])
@login_required
def delete_comment(comment_id):
    """删除评论"""
    comment = Comment.get_by_id(comment_id)
    if not comment:
        return jsonify({'code': 404, 'message': '评论不存在'}), 404
    
    user_id = get_jwt_identity()
    if comment['user_id'] != user_id:
        return jsonify({'code': 403, 'message': '无权删除此评论'}), 403
    
    try:
        Comment.delete(comment_id)
        return jsonify({'code': 0, 'message': '删除成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'删除失败: {str(e)}'}), 500


@comment_bp.route('/tasks/<int:task_id>/comments/count', methods=['GET'])
@login_required
def get_comment_count(task_id):
    """获取任务评论数量"""
    count = Comment.get_count_by_task(task_id)
    return jsonify({'code': 0, 'data': {'count': count}})
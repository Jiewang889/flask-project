"""
Bug标签路由
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps

from app.models_bug_tag import BugTag

bug_tag_bp = Blueprint('bug_tag', __name__)


def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@bug_tag_bp.route('/bug/tags', methods=['GET'])
@login_required
def get_tags():
    """获取所有标签"""
    tags = BugTag.get_all()
    return jsonify({'code': 0, 'data': tags})


@bug_tag_bp.route('/bug/tags', methods=['POST'])
@login_required
def create_tag():
    """创建标签"""
    data = request.get_json()
    name = data.get('name')
    
    if not name:
        return jsonify({'code': 400, 'message': '标签名称不能为空'}), 400
    
    try:
        tag_id = BugTag.create(
            name=name,
            color=data.get('color', '#6b7280'),
            description=data.get('description')
        )
        return jsonify({'code': 0, 'message': '创建成功', 'data': {'tag_id': tag_id}})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'创建失败: {str(e)}'}), 500


@bug_tag_bp.route('/bug/tags/<int:tag_id>', methods=['GET'])
@login_required
def get_tag(tag_id):
    """获取单个标签"""
    tag = BugTag.get_by_id(tag_id)
    if not tag:
        return jsonify({'code': 404, 'message': '标签不存在'}), 404
    return jsonify({'code': 0, 'data': tag})


@bug_tag_bp.route('/bug/tags/<int:tag_id>', methods=['PUT'])
@login_required
def update_tag(tag_id):
    """更新标签"""
    tag = BugTag.get_by_id(tag_id)
    if not tag:
        return jsonify({'code': 404, 'message': '标签不存在'}), 404
    
    data = request.get_json()
    try:
        BugTag.update(tag_id, data)
        return jsonify({'code': 0, 'message': '更新成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'更新失败: {str(e)}'}), 500


@bug_tag_bp.route('/bug/tags/<int:tag_id>', methods=['DELETE'])
@login_required
def delete_tag(tag_id):
    """删除标签"""
    tag = BugTag.get_by_id(tag_id)
    if not tag:
        return jsonify({'code': 404, 'message': '标签不存在'}), 404
    
    try:
        BugTag.delete(tag_id)
        return jsonify({'code': 0, 'message': '删除成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'删除失败: {str(e)}'}), 500


@bug_tag_bp.route('/bug/tags/init', methods=['POST'])
@login_required
def init_tags():
    """初始化默认标签"""
    try:
        BugTag.init_default_tags()
        return jsonify({'code': 0, 'message': '初始化成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'初始化失败: {str(e)}'}), 500


@bug_tag_bp.route('/bug/tags/batch', methods=['POST'])
@login_required
def batch_add_tags():
    """批量添加标签到Bug"""
    data = request.get_json()
    bug_id = data.get('bug_id')
    tag_ids = data.get('tag_ids', [])
    
    if not bug_id:
        return jsonify({'code': 400, 'message': 'BugID不能为空'}), 400
    
    try:
        BugTag.set_tags_for_bug(bug_id, tag_ids)
        return jsonify({'code': 0, 'message': '标签设置成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'操作失败: {str(e)}'}), 500


@bug_tag_bp.route('/bug/<int:bug_id>/tags', methods=['GET'])
@login_required
def get_bug_tags(bug_id):
    """获取Bug的标签"""
    tags = BugTag.get_tags_by_bug(bug_id)
    return jsonify({'code': 0, 'data': tags})
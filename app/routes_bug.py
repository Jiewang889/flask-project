"""
Bug管理相关路由 - 完整生命周期支持
"""
from flask import Blueprint, request, jsonify, render_template
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps

from app.models_bug import Bug
from app.models_task import Task
from app.models_auth import User
from app.utils import get_menu_data

bug_bp = Blueprint('bug', __name__)


def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@bug_bp.route('/bugs', methods=['GET'])
@login_required
def get_bugs():
    """Bug列表页面"""
    status = request.args.get('status')
    severity = request.args.get('severity')
    task_id = request.args.get('task_id')
    page = int(request.args.get('page', 1))
    
    if status:
        try:
            status = int(status)
        except ValueError:
            status = None
    if severity:
        try:
            severity = int(severity)
        except ValueError:
            severity = None
    if task_id:
        try:
            task_id = int(task_id)
        except ValueError:
            task_id = None
    
    bugs, total = Bug.get_all(
        task_id=task_id,
        status=status,
        severity=severity,
        page=page
    )
    
    summary = Bug.get_summary()
    users, _ = User.get_all()
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('bug/bug_list.html', 
                          bugs=bugs,
                          Bug=Bug,
                          total=total,
                          page=page,
                          status=status,
                          severity=severity,
                          task_id=task_id,
                          summary=summary,
                          users=users,
                          menu_data=menu_data)


@bug_bp.route('/bugs/new', methods=['GET'])
@login_required
def new_bug_page():
    """新建Bug页面"""
    task_id = request.args.get('task_id')
    users, _ = User.get_all()
    tasks, _ = Task.get_all(page=1, per_page=100)
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('bug/bug_form.html',
                          bug=None,
                          task_id=task_id,
                          tasks=tasks,
                          users=users,
                          menu_data=menu_data)


@bug_bp.route('/bugs', methods=['POST'])
@login_required
def create_bug():
    """创建Bug"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    title = data.get('title')
    description = data.get('description')
    severity = data.get('severity', 1)
    task_id = data.get('task_id')
    
    if not title:
        return jsonify({'code': 400, 'message': 'Bug标题不能为空'}), 400
    
    try:
        bug_id = Bug.create(
            task_id=task_id,
            title=title,
            description=description,
            severity=severity,
            reporter_id=user_id
        )
        return jsonify({'code': 0, 'message': 'Bug创建成功', 'data': {'bug_id': bug_id}})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'创建失败: {str(e)}'}), 500


@bug_bp.route('/bugs/<int:bug_id>', methods=['GET'])
@login_required
def get_bug(bug_id):
    """Bug详情页面"""
    bug = Bug.get_by_id(bug_id)
    if not bug:
        return jsonify({'code': 404, 'message': 'Bug不存在'}), 404
    
    history = Bug.get_history(bug_id)
    users, _ = User.get_all()
    tasks, _ = Task.get_all(page=1, per_page=100)
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('bug/bug_detail.html',
                          bug=bug,
                          Bug=Bug,
                          history=history,
                          tasks=tasks,
                          users=users,
                          menu_data=menu_data)


@bug_bp.route('/bugs/<int:bug_id>/edit', methods=['GET'])
@login_required
def edit_bug_page(bug_id):
    """编辑Bug页面"""
    bug = Bug.get_by_id(bug_id)
    if not bug:
        return jsonify({'code': 404, 'message': 'Bug不存在'}), 404
    
    users, _ = User.get_all()
    tasks, _ = Task.get_all(page=1, per_page=100)
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('bug/bug_form.html',
                          bug=bug,
                          tasks=tasks,
                          users=users,
                          menu_data=menu_data)


@bug_bp.route('/bugs/<int:bug_id>', methods=['PUT'])
@login_required
def update_bug(bug_id):
    """更新Bug"""
    bug = Bug.get_by_id(bug_id)
    if not bug:
        return jsonify({'code': 404, 'message': 'Bug不存在'}), 404
    
    data = request.get_json()
    update_data = {}
    
    if 'title' in data:
        update_data['title'] = data['title']
    if 'description' in data:
        update_data['description'] = data['description']
    if 'severity' in data:
        update_data['severity'] = data['severity']
    if 'status' in data:
        update_data['status'] = data['status']
    if 'assignee_id' in data:
        update_data['assignee_id'] = data['assignee_id']
    
    try:
        Bug.update(bug_id, update_data)
        return jsonify({'code': 0, 'message': '更新成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'更新失败: {str(e)}'}), 500


@bug_bp.route('/bugs/<int:bug_id>', methods=['DELETE'])
@login_required
def delete_bug(bug_id):
    """删除Bug"""
    bug = Bug.get_by_id(bug_id)
    if not bug:
        return jsonify({'code': 404, 'message': 'Bug不存在'}), 404
    
    try:
        Bug.delete(bug_id)
        return jsonify({'code': 0, 'message': '删除成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'删除失败: {str(e)}'}), 500


@bug_bp.route('/bugs/<int:bug_id>/assign', methods=['POST'])
@login_required
def assign_bug(bug_id):
    """分配Bug处理人"""
    user_id = get_jwt_identity()
    data = request.get_json()
    assignee_id = data.get('assignee_id')
    
    if not assignee_id:
        return jsonify({'code': 400, 'message': '请选择处理人'}), 400
    
    try:
        Bug.assign(bug_id, assignee_id, user_id, data.get('comment'))
        return jsonify({'code': 0, 'message': '分配成功'})
    except ValueError as e:
        return jsonify({'code': 400, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'code': 500, 'message': f'操作失败: {str(e)}'}), 500


@bug_bp.route('/bugs/<int:bug_id>/start', methods=['POST'])
@login_required
def start_fix(bug_id):
    """开始修复"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    try:
        Bug.start_fix(bug_id, user_id, data.get('comment'))
        return jsonify({'code': 0, 'message': '已开始修复'})
    except ValueError as e:
        return jsonify({'code': 400, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'code': 500, 'message': f'操作失败: {str(e)}'}), 500


@bug_bp.route('/bugs/<int:bug_id>/complete', methods=['POST'])
@login_required
def complete_fix(bug_id):
    """完成修复"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    try:
        Bug.complete_fix(bug_id, user_id, data.get('comment'))
        return jsonify({'code': 0, 'message': '修复完成'})
    except ValueError as e:
        return jsonify({'code': 400, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'code': 500, 'message': f'操作失败: {str(e)}'}), 500


@bug_bp.route('/bugs/<int:bug_id>/close', methods=['POST'])
@login_required
def close_bug(bug_id):
    """关闭Bug"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    try:
        Bug.close(bug_id, user_id, data.get('comment'))
        return jsonify({'code': 0, 'message': 'Bug已关闭'})
    except ValueError as e:
        return jsonify({'code': 400, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'code': 500, 'message': f'操作失败: {str(e)}'}), 500


@bug_bp.route('/bugs/<int:bug_id>/reopen', methods=['POST'])
@login_required
def reopen_bug(bug_id):
    """重新打开Bug"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    try:
        Bug.reopen(bug_id, user_id, data.get('comment'))
        return jsonify({'code': 0, 'message': 'Bug已重新打开'})
    except ValueError as e:
        return jsonify({'code': 400, 'message': str(e)}), 400
    except Exception as e:
        return jsonify({'code': 500, 'message': f'操作失败: {str(e)}'}), 500


@bug_bp.route('/bugs/batch', methods=['POST'])
@login_required
def batch_operation():
    """批量操作"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    bug_ids = data.get('bug_ids', [])
    action = data.get('action')
    
    if not bug_ids:
        return jsonify({'code': 400, 'message': '请选择Bug'}), 400
    
    success_count = 0
    fail_count = 0
    
    for bug_id in bug_ids:
        try:
            if action == 'assign':
                Bug.assign(bug_id, data.get('assignee_id'), user_id)
            elif action == 'start':
                Bug.start_fix(bug_id, user_id)
            elif action == 'complete':
                Bug.complete_fix(bug_id, user_id)
            elif action == 'close':
                Bug.close(bug_id, user_id)
            elif action == 'reopen':
                Bug.reopen(bug_id, user_id)
            elif action == 'delete':
                Bug.delete(bug_id)
            else:
                return jsonify({'code': 400, 'message': '无效的操作'}), 400
            success_count += 1
        except Exception:
            fail_count += 1
    
    return jsonify({
        'code': 0, 
        'message': f'批量操作完成，成功{success_count}条，失败{fail_count}条',
        'data': {'success': success_count, 'fail': fail_count}
    })
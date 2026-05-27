"""
改进建议相关路由
"""
import os
import uuid
from flask import Blueprint, request, jsonify, render_template
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps

from app.models_improvement import Improvement
from app.models_task import Task
from app.models_auth import User
from app.utils import get_menu_data

# 上传文件保存路径
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads', 'improvements')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

improvement_bp = Blueprint('improvement', __name__)


def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@improvement_bp.route('/improvements', methods=['GET'])
@login_required
def get_improvements():
    """改进建议列表页面"""
    status = request.args.get('status')
    category = request.args.get('category')
    task_id = request.args.get('task_id')
    page = int(request.args.get('page', 1))
    
    if status:
        try:
            status = int(status)
        except ValueError:
            status = None
    if category:
        try:
            category = int(category)
        except ValueError:
            category = None
    if task_id:
        try:
            task_id = int(task_id)
        except ValueError:
            task_id = None
    
    improvements, total = Improvement.get_all(
        task_id=task_id,
        status=status,
        category=category,
        page=page
    )
    
    summary = Improvement.get_summary()
    users, _ = User.get_all()
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('improvement/improvement_list.html', 
                          improvements=improvements,
                          total=total,
                          page=page,
                          status=status,
                          category=category,
                          task_id=task_id,
                          summary=summary,
                          users=users,
                          menu_data=menu_data)


@improvement_bp.route('/improvements/new', methods=['GET'])
@login_required
def new_improvement_page():
    """新建改进建议页面"""
    task_id = request.args.get('task_id')
    users, _ = User.get_all()
    tasks, _ = Task.get_all(page=1, per_page=100)
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('improvement/improvement_form.html',
                          improvement=None,
                          task_id=task_id,
                          tasks=tasks,
                          users=users,
                          menu_data=menu_data)


@improvement_bp.route('/improvements', methods=['POST'])
@login_required
def create_improvement():
    """创建改进建议"""
    user_id = get_jwt_identity()
    
    # 支持表单数据（包含文件上传）
    title = request.form.get('title')
    description = request.form.get('description')
    category = int(request.form.get('category', 0))
    task_id = request.form.get('task_id')
    
    if task_id:
        try:
            task_id = int(task_id)
        except ValueError:
            task_id = None
    
    # 处理附件上传
    attachment_paths = []
    if 'attachment' in request.files:
        files = request.files.getlist('attachment')
        for file in files:
            if file and file.filename:
                # 生成唯一文件名
                ext = os.path.splitext(file.filename)[1]
                new_filename = str(uuid.uuid4()) + ext
                file_path = os.path.join(UPLOAD_FOLDER, new_filename)
                file.save(file_path)
                attachment_paths.append('/uploads/improvements/' + new_filename)
    
    attachment = ','.join(attachment_paths) if attachment_paths else None
    
    if not title:
        return jsonify({'code': 400, 'message': '建议标题不能为空'}), 400
    
    try:
        imp_id = Improvement.create(
            task_id=task_id,
            title=title,
            description=description,
            category=category,
            proposer_id=user_id,
            attachment=attachment
        )
        return jsonify({'code': 0, 'message': '建议创建成功', 'data': {'imp_id': imp_id}})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'创建失败: {str(e)}'}), 500


@improvement_bp.route('/improvements/<int:imp_id>', methods=['GET'])
@login_required
def get_improvement(imp_id):
    """改进建议详情页面"""
    improvement = Improvement.get_by_id(imp_id)
    if not improvement:
        return jsonify({'code': 404, 'message': '建议不存在'}), 404
    
    users, _ = User.get_all()
    tasks, _ = Task.get_all(page=1, per_page=100)
    history = Improvement.get_history(imp_id)
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('improvement/improvement_form.html',
                          improvement=improvement,
                          tasks=tasks,
                          users=users,
                          history=history,
                          menu_data=menu_data)


@improvement_bp.route('/improvements/<int:imp_id>', methods=['PUT'])
@login_required
def update_improvement(imp_id):
    """更新改进建议"""
    improvement = Improvement.get_by_id(imp_id)
    if not improvement:
        return jsonify({'code': 404, 'message': '建议不存在'}), 404
    
    user_id = get_jwt_identity()
    update_data = {}
    
    # 支持表单数据（包含文件上传）
    if request.form:
        if 'title' in request.form:
            update_data['title'] = request.form['title']
        if 'description' in request.form:
            update_data['description'] = request.form['description']
        if 'category' in request.form:
            update_data['category'] = int(request.form['category'])
        if 'status' in request.form:
            update_data['status'] = int(request.form['status'])
            # 如果状态变为已拒绝，需要拒绝原因
            if update_data['status'] == 3:
                reject_reason = request.form.get('reject_reason', '').strip()
                if not reject_reason:
                    return jsonify({'code': 400, 'message': '拒绝原因不能为空'}), 400
                update_data['reject_reason'] = reject_reason
        if 'assignee_id' in request.form:
            update_data['assignee_id'] = int(request.form['assignee_id']) if request.form['assignee_id'] else None
        
        # 处理附件上传
        attachment_paths = []
        if 'attachment' in request.files:
            files = request.files.getlist('attachment')
            for file in files:
                if file and file.filename:
                    ext = os.path.splitext(file.filename)[1]
                    new_filename = str(uuid.uuid4()) + ext
                    file_path = os.path.join(UPLOAD_FOLDER, new_filename)
                    file.save(file_path)
                    attachment_paths.append('/uploads/improvements/' + new_filename)
        
        if attachment_paths:
            # 如果有新附件，合并旧附件
            existing_attachment = improvement.get('attachment', '')
            if existing_attachment:
                attachment_paths.extend(existing_attachment.split(','))
            update_data['attachment'] = ','.join(attachment_paths)
    else:
        # 兼容JSON格式
        data = request.get_json()
        if 'title' in data:
            update_data['title'] = data['title']
        if 'description' in data:
            update_data['description'] = data['description']
        if 'category' in data:
            update_data['category'] = data['category']
        if 'status' in data:
            update_data['status'] = data['status']
            # 如果状态变为已拒绝，需要拒绝原因
            if update_data['status'] == 3:
                reject_reason = data.get('reject_reason', '').strip()
                if not reject_reason:
                    return jsonify({'code': 400, 'message': '拒绝原因不能为空'}), 400
                update_data['reject_reason'] = reject_reason
        if 'assignee_id' in data:
            update_data['assignee_id'] = data['assignee_id']
    
    try:
        Improvement.update(imp_id, update_data, operator_id=user_id)
        return jsonify({'code': 0, 'message': '更新成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'更新失败: {str(e)}'}), 500


@improvement_bp.route('/improvements/<int:imp_id>', methods=['DELETE'])
@login_required
def delete_improvement(imp_id):
    """删除改进建议"""
    improvement = Improvement.get_by_id(imp_id)
    if not improvement:
        return jsonify({'code': 404, 'message': '建议不存在'}), 404
    
    try:
        Improvement.delete(imp_id)
        return jsonify({'code': 0, 'message': '删除成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'删除失败: {str(e)}'}), 500
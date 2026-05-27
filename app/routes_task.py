"""
任务工单相关路由
"""
import os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, current_app, send_file
from flask_jwt_extended import get_jwt_identity
from werkzeug.utils import secure_filename
import pymysql

from app.models_task import Task
from app.models_auth import User, get_dict_cursor
from app.models_dept import Department
from app.models_comment import Comment
from app.utils import get_menu_data
from app.decorators import login_required

task_bp = Blueprint('task', __name__)


@task_bp.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    """任务列表页面"""
    status = request.args.get('status')
    priority = request.args.get('priority')
    page = int(request.args.get('page', 1))
    initiator_id = request.args.get('initiator_id')
    initiator_name = request.args.get('initiator_name')
    dept_id = request.args.get('dept_id')
    assignee_id = request.args.get('assignee_id')
    accept_time_from = request.args.get('accept_time_from')
    accept_time_to = request.args.get('accept_time_to')
    estimated_date = request.args.get('estimated_date')
    
    # 状态转换
    if status and status != '':
        try:
            status = int(status)
        except ValueError:
            status = None
    else:
        status = None
    
    if priority and priority != '':
        try:
            priority = int(priority)
        except ValueError:
            priority = None
    else:
        priority = None
    
    # 处理发起人：支持用户ID（整数）和姓名（字符串）
    if initiator_id and initiator_id != '':
        try:
            initiator_id = int(initiator_id)
        except ValueError:
            # 如果不是数字，作为姓名搜索
            initiator_name = initiator_id
            initiator_id = None
    else:
        initiator_id = None
    
    if dept_id and dept_id != '':
        try:
            dept_id = int(dept_id)
        except ValueError:
            dept_id = None
    else:
        dept_id = None
    
    if assignee_id and assignee_id != '':
        try:
            assignee_id = int(assignee_id)
        except ValueError:
            assignee_id = None
    else:
        assignee_id = None
    
    tasks, total = Task.get_all(
        status=status, 
        priority=priority,
        initiator_id=initiator_id,
        initiator_name=initiator_name,
        assignee_id=assignee_id,
        dept_id=dept_id,
        accept_time_from=accept_time_from,
        accept_time_to=accept_time_to,
        estimated_date=estimated_date,
        page=page
    )
    
    departments = Department.get_all()
    # 确保 AI自动化部门存在
    ai_dept = Department.get_by_name('AI自动化部门')
    if not ai_dept:
        Department.create('AI自动化部门', '负责AI自动化相关工作')
        departments = Department.get_all()
    
    # 获取 AI 自动化相关部门的用户（支持多种可能的部门名称）
    cursor = get_dict_cursor()
    cursor.execute("""
        SELECT u.* FROM sys_user u
        JOIN sys_dept d ON u.dept_id = d.id
        WHERE (d.name LIKE '%AI自动化%' OR d.name LIKE '%自动化%' OR d.name LIKE '%AI%') AND u.status = 1
        ORDER BY u.real_name
    """)
    users = cursor.fetchall()
    cursor.close()
    
    # 获取所有任务的发起人（从tasks表中查询）
    cursor = get_dict_cursor()
    cursor.execute("""
        SELECT DISTINCT u.* FROM sys_user u
        JOIN tasks t ON u.id = t.initiator_id
        WHERE u.status = 1
        ORDER BY u.real_name
    """)
    initiators = cursor.fetchall()
    cursor.close()
    
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    summary = Task.get_summary()
    
    return render_template('task/task_list.html', 
                          tasks=tasks, 
                          total=total, 
                          page=page,
                          status=status,
                          priority=priority,
                          initiator_id=initiator_id,
                          dept_id=dept_id,
                          assignee_id=assignee_id,
                          accept_time_from=accept_time_from,
                          accept_time_to=accept_time_to,
                          estimated_date=estimated_date,
                          departments=departments,
                          users=users,
                          initiators=initiators,
                          menu_data=menu_data,
                          summary=summary)


@task_bp.route('/tasks/new', methods=['GET'])
@login_required
def new_task_page():
    """新建任务页面"""
    user_id = get_jwt_identity()
    user = User.get_by_id(user_id)
    departments = Department.get_all()
    # 确保 AI自动化部门存在
    ai_dept = Department.get_by_name('AI自动化部门')
    if not ai_dept:
        Department.create('AI自动化部门', '负责AI自动化相关工作')
        departments = Department.get_all()
    
    # 获取 AI 自动化相关部门的用户（支持多种可能的部门名称）
    cursor = get_dict_cursor()
    cursor.execute("""
        SELECT u.* FROM sys_user u
        JOIN sys_dept d ON u.dept_id = d.id
        WHERE (d.name LIKE '%AI自动化%' OR d.name LIKE '%自动化%' OR d.name LIKE '%AI%') AND u.status = 1
        ORDER BY u.real_name
    """)
    users = cursor.fetchall()
    cursor.close()
    menu_data = get_menu_data(user_id)
    
    return render_template('task/task_form.html', 
                          task=None,
                          user=user,
                          departments=departments,
                          users=users,
                          menu_data=menu_data)


@task_bp.route('/tasks', methods=['POST'])
@login_required
def create_task():
    """创建任务"""
    user_id = get_jwt_identity()
    
    dept_id = None
    description = None
    assignee_id = None
    estimated_time = None
    attachment = None
    priority = 2
    requirement_confirm = None
    
    if request.form:
        if 'dept_id' in request.form:
            dept_id = int(request.form['dept_id'])
        if 'description' in request.form:
            description = request.form['description']
        if 'assignee_id' in request.form:
            assignee_id = int(request.form['assignee_id']) if request.form['assignee_id'] else None
        if 'estimated_time' in request.form:
            estimated_time = request.form['estimated_time']
        if 'attachment' in request.form:
            attachment = request.form['attachment']
        if 'priority' in request.form:
            priority = int(request.form['priority'])
        if 'requirement_confirm' in request.form:
            requirement_confirm = request.form['requirement_confirm']
    else:
        data = request.get_json()
        if data:
            dept_id = data.get('dept_id')
            description = data.get('description')
            assignee_id = data.get('assignee_id')
            estimated_time = data.get('estimated_time')
            attachment = data.get('attachment')
            priority = data.get('priority', 2)
            requirement_confirm = data.get('requirement_confirm')
    
    if not dept_id or not description:
        return jsonify({'code': 400, 'message': '部门和任务描述不能为空'}), 400
    
    try:
        task_id = Task.create(initiator_id=user_id, 
                             dept_id=dept_id, 
                             description=description,
                             assignee_id=assignee_id,
                             estimated_time=estimated_time,
                             attachment=attachment,
                             priority=priority,
                             requirement_confirm=requirement_confirm)
        
        # 获取承接人姓名
        assignee_name = '未指定'
        if assignee_id:
            from app.models_task import get_dict_cursor
            cursor = get_dict_cursor()
            cursor.execute("SELECT real_name, username FROM sys_user WHERE id = %s", (assignee_id,))
            user = cursor.fetchone()
            if user:
                assignee_name = user.get('real_name', user.get('username', str(assignee_id)))
            else:
                assignee_name = str(assignee_id)
            cursor.close()
        
        # 添加创建任务的历史记录
        Task.add_history(
            task_id=task_id,
            operator_id=user_id,
            action='create',
            field_name='任务创建',
            old_value=None,
            new_value=f'部门: {dept_id}, 承接人: {assignee_name}',
            old_status=0,
            new_status=0
        )
        
        return jsonify({'code': 0, 'message': '任务创建成功', 'data': {'task_id': task_id}})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'创建失败: {str(e)}'}), 500


@task_bp.route('/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task(task_id):
    """任务详情页面"""
    task = Task.get_by_id(task_id)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'}), 404
    
    departments = Department.get_all()
    # 确保 AI自动化部门存在
    ai_dept = Department.get_by_name('AI自动化部门')
    if not ai_dept:
        Department.create('AI自动化部门', '负责AI自动化相关工作')
        departments = Department.get_all()
    
    # 获取 AI 自动化相关部门的用户（支持多种可能的部门名称）
    cursor = get_dict_cursor()
    cursor.execute("""
        SELECT u.* FROM sys_user u
        JOIN sys_dept d ON u.dept_id = d.id
        WHERE (d.name LIKE '%AI自动化%' OR d.name LIKE '%自动化%' OR d.name LIKE '%AI%') AND u.status = 1
        ORDER BY u.real_name
    """)
    users = cursor.fetchall()
    cursor.close()
    history = Task.get_history(task_id)
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('task/task_form.html', 
                          task=task,
                          departments=departments,
                          users=users,
                          history=history,
                          menu_data=menu_data)


@task_bp.route('/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    """更新任务"""
    task = Task.get_by_id(task_id)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'}), 404
    
    user_id = get_jwt_identity()
    update_data = {}
    
    # 保存原状态用于历史记录
    update_data['old_status'] = task.get('status')
    
    # 支持表单数据（包含文件上传）
    if request.form:
        if 'dept_id' in request.form:
            update_data['dept_id'] = int(request.form['dept_id'])
        if 'description' in request.form:
            update_data['description'] = request.form['description']
        if 'assignee_id' in request.form:
            update_data['assignee_id'] = int(request.form['assignee_id']) if request.form['assignee_id'] else None
            if update_data['assignee_id'] and not task.get('accept_time'):
                update_data['accept_time'] = Task.get_current_time()
        if 'status' in request.form:
            update_data['status'] = int(request.form['status'])
        if 'estimated_time' in request.form:
            update_data['estimated_time'] = request.form['estimated_time']
        if 'progress_report' in request.form:
            update_data['progress_report'] = request.form['progress_report']
        if 'actual_delivery_time' in request.form:
            update_data['actual_delivery_time'] = request.form['actual_delivery_time']
        if 'budget_performance' in request.form:
            update_data['budget_performance'] = request.form['budget_performance']
        if 'actual_performance' in request.form:
            update_data['actual_performance'] = request.form['actual_performance']
        if 'maintenance_performance' in request.form:
            update_data['maintenance_performance'] = request.form['maintenance_performance']
        if 'requirement_confirm' in request.form:
            update_data['requirement_confirm'] = request.form['requirement_confirm']
        
        # 处理交付文件上传
        delivery_paths = []
        if 'delivery_attachment' in request.files:
            files = request.files.getlist('delivery_attachment')
            for file in files:
                if file and file.filename:
                    ext = os.path.splitext(file.filename)[1]
                    new_filename = str(uuid.uuid4()) + ext
                    upload_dir = os.path.join(current_app.config['UPLOAD_BASE_PATH'], 'task_attachments')
                    if not os.path.exists(upload_dir):
                        os.makedirs(upload_dir)
                    file_path = os.path.join(upload_dir, new_filename)
                    file.save(file_path)
                    delivery_paths.append('/uploads/task_attachments/' + new_filename)
        
        if delivery_paths:
            # 如果有新交付文件，合并旧文件
            existing_delivery = task.get('delivery_attachment', '') if task else ''
            if existing_delivery:
                delivery_paths.extend(existing_delivery.split(','))
            update_data['delivery_attachment'] = ','.join(delivery_paths)
    else:
        # 兼容JSON格式
        data = request.get_json()
        if 'dept_id' in data:
            update_data['dept_id'] = data['dept_id']
        if 'description' in data:
            update_data['description'] = data['description']
        if 'assignee_id' in data:
            update_data['assignee_id'] = data['assignee_id']
            if data['assignee_id'] and task and not task.get('accept_time'):
                update_data['accept_time'] = data.get('accept_time') or Task.get_current_time()
        if 'status' in data:
            update_data['status'] = data['status']
        if 'estimated_time' in data:
            update_data['estimated_time'] = data['estimated_time']
        if 'attachment' in data:
            update_data['attachment'] = data['attachment']
        if 'delivery_attachment' in data:
            update_data['delivery_attachment'] = data['delivery_attachment']
        if 'progress_report' in data:
            update_data['progress_report'] = data['progress_report']
        if 'actual_delivery_time' in data:
            update_data['actual_delivery_time'] = data['actual_delivery_time']
        if 'budget_performance' in data:
            update_data['budget_performance'] = data['budget_performance']
        if 'actual_performance' in data:
            update_data['actual_performance'] = data['actual_performance']
        if 'maintenance_performance' in data:
            update_data['maintenance_performance'] = data['maintenance_performance']
        if 'requirement_confirm' in data:
            update_data['requirement_confirm'] = data['requirement_confirm']
    
    try:
        Task.update(task_id, update_data, operator_id=user_id)
        return jsonify({'code': 0, 'message': '更新成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'更新失败: {str(e)}'}), 500


@task_bp.route('/tasks/<int:task_id>/history', methods=['GET'])
@login_required
def get_task_history(task_id):
    """获取任务历史记录"""
    try:
        history = Task.get_history(task_id)
        return jsonify({'code': 0, 'data': history})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'获取历史记录失败: {str(e)}'}), 500

@task_bp.route('/tasks/<int:task_id>/accept', methods=['POST'])
@login_required
def accept_task(task_id):
    """承接任务"""
    user_id = get_jwt_identity()
    
    try:
        Task.update(task_id, {
            'assignee_id': user_id,
            'status': 1,
            'accept_time': Task.get_current_time()
        })
        return jsonify({'code': 0, 'message': '承接成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'承接失败: {str(e)}'}), 500


@task_bp.route('/tasks/<int:task_id>/complete', methods=['POST'])
@login_required
def complete_task(task_id):
    """完成任务"""
    try:
        Task.update(task_id, {
            'status': 3,
            'completed_time': Task.get_current_time()
        })
        return jsonify({'code': 0, 'message': '完成成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'完成失败: {str(e)}'}), 500


@task_bp.route('/tasks/<int:task_id>/cancel', methods=['POST'])
@login_required
def cancel_task(task_id):
    """取消任务"""
    try:
        Task.update(task_id, {'status': 5})
        return jsonify({'code': 0, 'message': '取消成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'取消失败: {str(e)}'}), 500


@task_bp.route('/tasks/<int:task_id>/reject', methods=['POST'])
@login_required
def reject_task(task_id):
    """不承接任务"""
    try:
        Task.update(task_id, {'status': 6})
        return jsonify({'code': 0, 'message': '已设置为不承接'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'操作失败: {str(e)}'}), 500


ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'pdf', 'doc', 'docx', 'txt', 'xlsx', 'xls', 'zip', 'rar', '7z'}


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


@task_bp.route('/tasks/<int:task_id>/upload', methods=['POST'])
@login_required
def upload_task_attachment(task_id):
    """上传任务附件"""
    task = Task.get_by_id(task_id)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'}), 404
    
    if 'file' not in request.files:
        return jsonify({'code': 400, 'message': '没有选择文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'code': 400, 'message': '没有选择文件'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'code': 400, 'message': '不支持的文件类型'}), 400
    
    try:
        upload_dir = os.path.join(current_app.config['UPLOAD_BASE_PATH'], 'task_attachments')
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)
        
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        unique_filename = f"{task_id}_{timestamp}_{filename}"
        file_path = os.path.join(upload_dir, unique_filename)
        
        file.save(file_path)
        
        existing_attachment = task.get('attachment')
        if existing_attachment:
            new_attachment = existing_attachment + ',' + unique_filename
        else:
            new_attachment = unique_filename
        
        Task.update(task_id, {'attachment': new_attachment})
        
        return jsonify({
            'code': 0, 
            'message': '上传成功', 
            'data': {
                'filename': unique_filename,
                'original_name': file.filename
            }
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'上传失败: {str(e)}'}), 500


@task_bp.route('/tasks/<int:task_id>/attachments', methods=['GET'])
@login_required
def get_task_attachments(task_id):
    """获取任务附件列表"""
    task = Task.get_by_id(task_id)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'}), 404
    
    attachment = task.get('attachment')
    if not attachment:
        return jsonify({'code': 0, 'message': 'success', 'data': []})
    
    attachments = attachment.split(',')
    result = []
    
    for filename in attachments:
        if filename:
            file_path = os.path.join(current_app.config['UPLOAD_BASE_PATH'], 'task_attachments', filename)
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                result.append({
                    'filename': filename,
                    'size': file_size,
                    'is_exists': True
                })
            else:
                result.append({
                    'filename': filename,
                    'size': 0,
                    'is_exists': False
                })
    
    return jsonify({'code': 0, 'message': 'success', 'data': result})


@task_bp.route('/tasks/attachment/<path:filename>', methods=['GET'])
@login_required
def download_attachment(filename):
    """下载任务附件"""
    file_path = os.path.join(current_app.config['UPLOAD_BASE_PATH'], 'task_attachments', filename)
    
    if not os.path.exists(file_path):
        return jsonify({'code': 404, 'message': '文件不存在'}), 404
    
    try:
        return send_file(file_path, as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({'code': 500, 'message': f'下载失败: {str(e)}'}), 500
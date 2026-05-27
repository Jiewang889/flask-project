"""
账号申请相关路由
"""
from flask import Blueprint, request, jsonify, render_template
from app.models_dept import Department, UserApplication
from app.models_auth import User

applicant_bp = Blueprint('applicant', __name__)


@applicant_bp.route('/apply', methods=['GET'])
def apply_page():
    """账号注册页面"""
    depts = Department.get_all()
    return render_template('auth/apply.html', departments=depts)


@applicant_bp.route('/register', methods=['POST'])
def register():
    """账号注册接口"""
    data = request.get_json() if request.is_json else request.form
    
    username = data.get('username')
    password = data.get('password')
    real_name = data.get('real_name')
    phone = data.get('phone')
    email = data.get('email')
    dept_id = data.get('dept_id')
    
    # 参数验证
    if not username:
        return jsonify({'code': 400, 'message': '用户名不能为空'}), 400
    
    if not password:
        return jsonify({'code': 400, 'message': '密码不能为空'}), 400
    
    if len(password) < 6:
        return jsonify({'code': 400, 'message': '密码长度至少6位'}), 400
    
    if not real_name:
        return jsonify({'code': 400, 'message': '姓名不能为空'}), 400
    
    if not phone:
        return jsonify({'code': 400, 'message': '手机号不能为空'}), 400
    
    if not email:
        return jsonify({'code': 400, 'message': '邮箱不能为空'}), 400
    
    if not dept_id:
        return jsonify({'code': 400, 'message': '请选择部门'}), 400
    
    try:
        dept_id = int(dept_id)
    except ValueError:
        return jsonify({'code': 400, 'message': '部门ID格式错误'}), 400
    
    # 验证部门是否存在
    dept = Department.get_by_id(dept_id)
    if not dept:
        return jsonify({'code': 400, 'message': '部门不存在'}), 400
    
    # 检查用户名是否已存在
    if User.get_by_username(username):
        return jsonify({'code': 400, 'message': '用户名已存在'}), 400
    
    # 检查邮箱是否已使用
    from app.models_dept import get_dict_cursor
    cursor = get_dict_cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM sys_user WHERE email = %s", (email,))
    if cursor.fetchone()['cnt'] > 0:
        cursor.close()
        return jsonify({'code': 400, 'message': '该邮箱已被注册'}), 400
    
    # 检查手机号是否已使用
    cursor.execute("SELECT COUNT(*) as cnt FROM sys_user WHERE phone = %s", (phone,))
    if cursor.fetchone()['cnt'] > 0:
        cursor.close()
        return jsonify({'code': 400, 'message': '该手机号已被注册'}), 400
    
    cursor.close()
    
    # 创建用户（新用户默认待审批状态）
    try:
        user_id = User.create(
            username=username,
            password=password,
            email=email,
            real_name=real_name,
            phone=phone,
            dept_id=dept_id,
            auto_approve=False  # 新注册用户需要审批
        )
        
        return jsonify({
            'code': 0,
            'message': '注册成功，请等待管理员审批',
            'data': {'user_id': user_id, 'username': username}
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'注册失败: {str(e)}'}), 500


@applicant_bp.route('/departments', methods=['GET'])
def get_departments():
    """获取部门列表"""
    depts = Department.get_all()
    return jsonify({'code': 0, 'data': depts})


@applicant_bp.route('/applications', methods=['GET'])
def get_applications():
    """获取申请列表（超级管理员）"""
    from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
    from app.models_auth import User
    
    try:
        verify_jwt_in_request(locations=['cookies', 'headers'])
        user_id = get_jwt_identity()
        user = User.get_by_id(user_id)
    except:
        from flask import redirect, url_for
        return redirect(url_for('auth.login'))
    
    if not user or user.get('username') != 'admin':
        return render_template('auth/no_permission.html'), 403
    
    status = request.args.get('status')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    if status:
        try:
            status = int(status)
        except ValueError:
            status = None
    
    apps, total = UserApplication.get_all(status, page, per_page)
    
    return render_template('applicant/applications.html', 
                          applications=apps, 
                          total=total,
                          page=page,
                          per_page=per_page,
                          menu_data=[])


@applicant_bp.route('/applications/<int:app_id>', methods=['GET'])
def get_application(app_id):
    """获取单个申请详情"""
    from flask_jwt_extended import jwt_required
    
    try:
        jwt_required()(lambda: None)()
    except:
        return jsonify({'code': 401, 'message': '未登录'}), 401
    
    app = UserApplication.get_by_id(app_id)
    if not app:
        return jsonify({'code': 404, 'message': '申请不存在'}), 404
    
    return jsonify({'code': 0, 'data': app})


@applicant_bp.route('/applications/<int:app_id>/approve', methods=['POST'])
def approve_application(app_id):
    """批准申请"""
    from flask_jwt_extended import jwt_required, get_jwt_identity
    
    try:
        jwt_required()(lambda: None)()
        user_id = get_jwt_identity()
    except:
        return jsonify({'code': 401, 'message': '未登录'}), 401
    
    success, result = UserApplication.approve(app_id, approved_by=user_id)
    
    if not success:
        return jsonify({'code': 400, 'message': result}), 400
    
    return jsonify({
        'code': 0,
        'message': '申请已批准',
        'data': {
            'username': result['username'],
            'password': result['password'],
            'tip': '密码为手机号后6位，请提醒用户及时修改'
        }
    })


@applicant_bp.route('/applications/<int:app_id>/reject', methods=['POST'])
def reject_application(app_id):
    """拒绝申请"""
    from flask_jwt_extended import jwt_required, get_jwt_identity
    
    try:
        jwt_required()(lambda: None)()
        user_id = get_jwt_identity()
    except:
        return jsonify({'code': 401, 'message': '未登录'}), 401
    
    data = request.get_json()
    reason = data.get('reason', '')
    
    success, result = UserApplication.reject(app_id, reject_reason=reason, rejected_by=user_id)
    
    if not success:
        return jsonify({'code': 400, 'message': result}), 400
    
    return jsonify({'code': 0, 'message': result})
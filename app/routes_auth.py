"""
认证相关路由
"""
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, make_response
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, verify_jwt_in_request,
    set_access_cookies, set_refresh_cookies, unset_jwt_cookies,
    decode_token
)
from functools import wraps
from app.models_auth import User, Role, Permission, UserRole, RolePermission

auth_bp = Blueprint('auth', __name__)


def login_required(f):
    """登录装饰器 - 支持从headers和cookies读取token"""
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


def permission_required(permission_code):
    """权限装饰器 - 支持从headers和cookies读取token"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            import logging
            logger = logging.getLogger(__name__)
            
            try:
                verify_jwt_in_request(locations=['cookies', 'headers'])
                user_id = get_jwt_identity()
                logger.info(f"权限检查 - 用户ID: {user_id}")
                
                perms = RolePermission.get_user_permissions(user_id)
                perm_codes = [p['code'] for p in perms]
                
                if permission_code not in perm_codes:
                    return jsonify({'code': 403, 'message': '无权限访问'}), 403
                
                return f(*args, **kwargs)
            except Exception as e:
                logger.error(f"权限检查失败: {str(e)}")
                raise
        return decorated_function
    return decorator


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面/接口"""
    if request.method == 'GET':
        return render_template('auth/login.html')
    
    data = request.get_json() if request.is_json else request.form
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'code': 400, 'message': '用户名和密码不能为空'}), 400
    
    user = User.get_by_username(username)
    if not user:
        return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401
    
    if user['status'] != 1:
        return jsonify({'code': 401, 'message': '账户已禁用'}), 401
    
    if user.get('approval_status') == 0:
        return jsonify({'code': 401, 'message': '您的账号正在等待审批，请联系管理员'}), 401
    
    if user.get('approval_status') == 2:
        return jsonify({'code': 401, 'message': '您的账号已被拒绝，请联系管理员'}), 401
    
    if not User.verify_password(user['password_hash'], password):
        return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401
    
    User.update_last_login(user['id'])
    
    access_token = create_access_token(identity=str(user['id']))
    refresh_token = create_refresh_token(identity=str(user['id']))
    
    response = jsonify({
        'code': 0,
        'message': '登录成功',
        'data': {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'real_name': user['real_name'],
                'email': user['email'],
                'phone': user['phone'],
                'dept_id': user['dept_id']
            }
        }
    })
    
    set_access_cookies(response, access_token)
    set_refresh_cookies(response, refresh_token)
    
    return response


@auth_bp.route('/logout')
@login_required
def logout():
    """登出"""
    response = make_response(redirect(url_for('auth.login')))
    unset_jwt_cookies(response)
    return response


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """刷新token"""
    user_id = get_jwt_identity()
    access_token = create_access_token(identity=user_id)
    return jsonify({'code': 0, 'access_token': access_token})


@auth_bp.route('/profile', methods=['GET'])
@login_required
def profile():
    """个人信息页面"""
    from app.models_dept import Department
    from app.utils import get_menu_data
    
    user_id = get_jwt_identity()
    user = User.get_by_id(user_id)
    departments = Department.get_all()
    menu_data = get_menu_data(user_id)
    
    return render_template('auth/profile.html', user=user, departments=departments, menu_data=menu_data)


@auth_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """更新个人信息"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    update_data = {}
    if 'real_name' in data and data['real_name']:
        update_data['real_name'] = data['real_name']
    if 'phone' in data and data['phone']:
        update_data['phone'] = data['phone']
    if 'email' in data and data['email']:
        update_data['email'] = data['email']
    if 'dept_id' in data and data['dept_id']:
        update_data['dept_id'] = data['dept_id']
    
    User.update(user_id, update_data)
    
    return jsonify({'code': 0, 'message': '修改成功'})


@auth_bp.route('/change-password', methods=['GET'])
@login_required
def change_password_page():
    """修改密码页面"""
    from app.utils import get_menu_data
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    return render_template('auth/change_password.html', menu_data=menu_data)


@auth_bp.route('/change-password', methods=['PUT'])
@login_required
def change_password():
    """修改密码"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    
    if not old_password or not new_password:
        return jsonify({'code': 400, 'message': '请输入原密码和新密码'}), 400
    
    if len(new_password) < 6:
        return jsonify({'code': 400, 'message': '新密码长度至少6位'}), 400
    
    user = User.get_by_id(user_id)
    if not User.verify_password(user['password_hash'], old_password):
        return jsonify({'code': 400, 'message': '原密码不正确'}), 400
    
    User.update_password(user_id, new_password)
    
    return jsonify({'code': 0, 'message': '密码修改成功'})


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    """获取当前用户信息"""
    user_id = get_jwt_identity()
    user = User.get_by_id(user_id)
    
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404
    
    roles = UserRole.get_user_roles(user_id)
    perms = RolePermission.get_user_permissions(user_id)
    
    return jsonify({
        'code': 0,
        'data': {
            'id': user['id'],
            'username': user['username'],
            'real_name': user['real_name'],
            'email': user['email'],
            'phone': user['phone'],
            'roles': [r['name'] for r in roles],
            'permissions': [p['code'] for p in perms]
        }
    })


@auth_bp.route('/users', methods=['GET'])
@permission_required('user_manage')
def get_users():
    """获取用户列表"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    users, total = User.get_all(page, per_page)
    
    return jsonify({
        'code': 0,
        'data': {
            'list': users,
            'total': total,
            'page': page,
            'per_page': per_page
        }
    })


@auth_bp.route('/users/<int:user_id>', methods=['GET'])
@permission_required('user_manage')
def get_user(user_id):
    """获取单个用户"""
    user = User.get_by_id(user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404
    
    roles = UserRole.get_user_roles(user_id)
    
    return jsonify({
        'code': 0,
        'data': {
            'user': user,
            'roles': roles
        }
    })


@auth_bp.route('/users', methods=['POST'])
@permission_required('user_manage')
def create_user():
    """创建用户"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'code': 400, 'message': '用户名和密码不能为空'}), 400
    
    if User.get_by_username(username):
        return jsonify({'code': 400, 'message': '用户名已存在'}), 400
    
    user_id = User.create(
        username=username,
        password=password,
        email=data.get('email'),
        real_name=data.get('real_name'),
        phone=data.get('phone')
    )
    
    return jsonify({'code': 0, 'message': '创建成功', 'data': {'id': user_id}})


@auth_bp.route('/users/<int:user_id>', methods=['PUT'])
@permission_required('user_manage')
def update_user(user_id):
    """更新用户"""
    data = request.get_json()
    
    update_data = {}
    if 'email' in data:
        update_data['email'] = data['email']
    if 'real_name' in data:
        update_data['real_name'] = data['real_name']
    if 'phone' in data:
        update_data['phone'] = data['phone']
    if 'status' in data:
        update_data['status'] = data['status']
    
    User.update(user_id, update_data)
    
    return jsonify({'code': 0, 'message': '更新成功'})


@auth_bp.route('/users/<int:user_id>/password', methods=['PUT'])
@permission_required('user_manage')
def update_user_password(user_id):
    """更新用户密码"""
    data = request.get_json()
    new_password = data.get('password')
    
    if not new_password:
        return jsonify({'code': 400, 'message': '密码不能为空'}), 400
    
    User.update_password(user_id, new_password)
    
    return jsonify({'code': 0, 'message': '密码更新成功'})


@auth_bp.route('/users/<int:user_id>/roles', methods=['POST'])
@permission_required('user_manage')
def assign_user_roles(user_id):
    """为用户分配角色"""
    data = request.get_json()
    role_ids = data.get('role_ids', [])
    
    from app.models_auth import get_db, get_dict_cursor
    cursor = get_dict_cursor()
    cursor.execute("DELETE FROM user_roles WHERE user_id = %s", (user_id,))
    get_db().commit()
    cursor.close()
    
    for role_id in role_ids:
        UserRole.assign(user_id, role_id)
    
    return jsonify({'code': 0, 'message': '角色分配成功'})


@auth_bp.route('/roles', methods=['GET'])
@permission_required('role_manage')
def get_roles():
    """获取角色列表"""
    roles = Role.get_all()
    return jsonify({'code': 0, 'data': roles})


@auth_bp.route('/roles', methods=['POST'])
@permission_required('role_manage')
def create_role():
    """创建角色"""
    data = request.get_json()
    name = data.get('name')
    description = data.get('description', '')
    
    if not name:
        return jsonify({'code': 400, 'message': '角色名称不能为空'}), 400
    
    if Role.get_by_name(name):
        return jsonify({'code': 400, 'message': '角色名称已存在'}), 400
    
    role_id = Role.create(name, description)
    
    return jsonify({'code': 0, 'message': '创建成功', 'data': {'id': role_id}})


@auth_bp.route('/roles/<int:role_id>', methods=['PUT'])
@permission_required('role_manage')
def update_role(role_id):
    """更新角色"""
    data = request.get_json()
    
    update_data = {}
    if 'name' in data:
        update_data['name'] = data['name']
    if 'description' in data:
        update_data['description'] = data['description']
    if 'status' in data:
        update_data['status'] = data['status']
    
    Role.update(role_id, update_data)
    
    return jsonify({'code': 0, 'message': '更新成功'})


@auth_bp.route('/roles/<int:role_id>', methods=['DELETE'])
@permission_required('role_manage')
def delete_role(role_id):
    """删除角色"""
    Role.delete(role_id)
    return jsonify({'code': 0, 'message': '删除成功'})


@auth_bp.route('/roles/<int:role_id>/permissions', methods=['GET'])
@permission_required('role_manage')
def get_role_permissions(role_id):
    """获取角色权限"""
    perms = RolePermission.get_role_permissions(role_id)
    return jsonify({'code': 0, 'data': perms})


@auth_bp.route('/roles/<int:role_id>/permissions', methods=['POST'])
@permission_required('role_manage')
def set_role_permissions(role_id):
    """设置角色权限"""
    data = request.get_json()
    permission_ids = data.get('permission_ids', [])
    
    RolePermission.set_role_permissions(role_id, permission_ids)
    
    return jsonify({'code': 0, 'message': '权限设置成功'})


@auth_bp.route('/permissions', methods=['GET'])
@permission_required('permission_manage')
def get_permissions():
    """获取权限列表"""
    perms = Permission.get_all()
    return jsonify({'code': 0, 'data': perms})


@auth_bp.route('/permissions/grouped', methods=['GET'])
@permission_required('permission_manage')
def get_permissions_grouped():
    """按模块分组获取权限"""
    perms = Permission.get_by_module()
    return jsonify({'code': 0, 'data': perms})


@auth_bp.route('/permissions', methods=['POST'])
@permission_required('permission_manage')
def create_permission():
    """创建权限"""
    data = request.get_json()
    name = data.get('name')
    code = data.get('code')
    
    if not name or not code:
        return jsonify({'code': 400, 'message': '权限名称和标识不能为空'}), 400
    
    if Permission.get_by_code(code):
        return jsonify({'code': 400, 'message': '权限标识已存在'}), 400
    
    perm_id = Permission.create(
        name=name,
        code=code,
        description=data.get('description', ''),
        module=data.get('module', '')
    )
    
    return jsonify({'code': 0, 'message': '创建成功', 'data': {'id': perm_id}})


# ========== 账号审批相关路由 ==========
@auth_bp.route('/approval', methods=['GET'])
@permission_required('user_approval')
def approval_page():
    """账号审批页面"""
    return render_template('auth/approval.html')


@auth_bp.route('/users/pending', methods=['GET'])
@permission_required('user_approval')
def get_pending_users():
    """获取待审批用户列表"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    users, total = User.get_pending_users(page, per_page)
    
    return jsonify({
        'code': 0,
        'data': {
            'list': users,
            'total': total,
            'page': page,
            'per_page': per_page
        }
    })


@auth_bp.route('/users/<int:user_id>/approve', methods=['POST'])
@permission_required('user_approval')
def approve_user(user_id):
    """批准用户"""
    user_id_jwt = get_jwt_identity()
    
    success = User.approve_user(user_id, approved_by=user_id_jwt)
    
    if not success:
        return jsonify({'code': 400, 'message': '审批失败，用户不存在或状态不允许'}), 400
    
    return jsonify({'code': 0, 'message': '审批通过'})


@auth_bp.route('/users/<int:user_id>/reject', methods=['POST'])
@permission_required('user_approval')
def reject_user(user_id):
    """拒绝用户"""
    user_id_jwt = get_jwt_identity()
    data = request.get_json()
    reason = data.get('reason', '')
    
    success = User.reject_user(user_id, reject_reason=reason, rejected_by=user_id_jwt)
    
    if not success:
        return jsonify({'code': 400, 'message': '拒绝失败，用户不存在或状态不允许'}), 400
    
    return jsonify({'code': 0, 'message': '已拒绝该用户'})
"""
菜单权限管理相关路由
"""
from flask import Blueprint, request, jsonify, render_template, redirect, url_for
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.models_menu import Menu, DeptMenu
from app.models_dept import Department
from app.models_auth import UserRole
from app.utils import get_menu_data

permission_bp = Blueprint('permission', __name__)


def check_super_admin():
    """检查是否是超级管理员"""
    user_id = get_jwt_identity()
    roles = UserRole.get_user_roles(user_id)
    return any(role.get('name') in ['admin', 'super_admin'] for role in roles)


@permission_bp.route('/menu/settings')
@jwt_required()
def menu_settings():
    """菜单权限设置页面"""
    if not check_super_admin():
        return "您没有权限访问此页面", 403
    
    departments = Department.get_all()
    all_menus = Menu.get_menu_hierarchy()
    
    return render_template('permission/menu_settings.html',
                          departments=departments,
                          all_menus=all_menus)


@permission_bp.route('/api/dept/<int:dept_id>/menus')
@jwt_required()
def get_dept_menus(dept_id):
    """获取部门的菜单权限"""
    if not check_super_admin():
        return jsonify({'code': 403, 'message': '您没有权限'}), 403
    
    menu_ids = DeptMenu.get_dept_menus(dept_id)
    return jsonify({'code': 0, 'data': menu_ids})


@permission_bp.route('/api/dept/<int:dept_id>/menus', methods=['PUT'])
@jwt_required()
def update_dept_menus(dept_id):
    """更新部门的菜单权限"""
    if not check_super_admin():
        return jsonify({'code': 403, 'message': '您没有权限'}), 403
    
    data = request.get_json()
    menu_ids = data.get('menu_ids', [])
    
    try:
        DeptMenu.set_dept_menus(dept_id, menu_ids)
        return jsonify({'code': 0, 'message': '保存成功'})
    except Exception as e:
        return jsonify({'code': 500, 'message': f'保存失败: {str(e)}'}), 500

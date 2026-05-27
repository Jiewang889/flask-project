import random


# 仪表盘的数据
def get_dashboard_data(user_id=None):
    """
    获取仪表盘数据 - 支持按用户ID获取关联数据
    """
    try:
        from app.models_auth import get_dict_cursor
        
        cursor = get_dict_cursor()
        
        data = {
            "total_tasks": 0,
            "my_tasks": 0,
            "pending_tasks": 0,
            "completed_tasks": 0,
            "total_bugs": 0,
            "my_bugs": 0,
            "pending_bugs": 0,
            "total_comments": 0,
            "my_comments": 0
        }
        
        # 查询总任务数
        cursor.execute("SELECT COUNT(*) as count FROM tasks")
        result = cursor.fetchone()
        data["total_tasks"] = result['count'] if result else 0
        
        # 查询我的任务数
        if user_id:
            cursor.execute("SELECT COUNT(*) as count FROM tasks WHERE assignee_id = %s", (user_id,))
            result = cursor.fetchone()
            data["my_tasks"] = result['count'] if result else 0
            
            # 查询我发起的待处理任务
            cursor.execute("SELECT COUNT(*) as count FROM tasks WHERE initiator_id = %s AND status != 3 AND status != 4", (user_id,))
            result = cursor.fetchone()
            data["pending_tasks"] = result['count'] if result else 0
            
            # 查询我完成的任务
            cursor.execute("SELECT COUNT(*) as count FROM tasks WHERE assignee_id = %s AND status = 3", (user_id,))
            result = cursor.fetchone()
            data["completed_tasks"] = result['count'] if result else 0
        
        # 查询Bug总数
        cursor.execute("SELECT COUNT(*) as count FROM bugs")
        result = cursor.fetchone()
        data["total_bugs"] = result['count'] if result else 0
        
        # 查询我负责的Bug
        if user_id:
            cursor.execute("SELECT COUNT(*) as count FROM bugs WHERE assignee_id = %s", (user_id,))
            result = cursor.fetchone()
            data["my_bugs"] = result['count'] if result else 0
            
            # 查询我报告的待修复Bug
            cursor.execute("SELECT COUNT(*) as count FROM bugs WHERE reporter_id = %s AND status < 2", (user_id,))
            result = cursor.fetchone()
            data["pending_bugs"] = result['count'] if result else 0
        
        # 查询评论总数
        cursor.execute("SELECT COUNT(*) as count FROM comments")
        result = cursor.fetchone()
        data["total_comments"] = result['count'] if result else 0
        
        # 查询我的评论数
        if user_id:
            cursor.execute("SELECT COUNT(*) as count FROM comments WHERE user_id = %s", (user_id,))
            result = cursor.fetchone()
            data["my_comments"] = result['count'] if result else 0
        
        cursor.close()
        
        return data
        
    except Exception as e:
        print(f"数据库查询失败: {e}")
        # 返回模拟数据
        return {
            "total_tasks": random.randint(50, 100),
            "my_tasks": random.randint(5, 15),
            "pending_tasks": random.randint(2, 8),
            "completed_tasks": random.randint(10, 30),
            "total_bugs": random.randint(10, 30),
            "my_bugs": random.randint(2, 8),
            "pending_bugs": random.randint(1, 5),
            "total_comments": random.randint(50, 150),
            "my_comments": random.randint(5, 20)
        }


# 最近活动数据
def get_recent_activities(user_id=None):
    """
    获取最近活动
    优先从数据库获取，如果数据库不可用则返回模拟数据
    """
    # try:
    #     from app.models import Activity
    #     activity_model = Activity()
    #     db_activities = activity_model.get_recent_activities(limit=4)
    #
    #     if db_activities:
    #         # 转换数据库活动数据为前端所需格式
    #         activities = []
    #         icon_map = {
    #             'login': 'sign-in-alt',
    #             'logout': 'sign-out-alt',
    #             'upload': 'cloud-upload-alt',
    #             'download': 'cloud-download-alt',
    #             'create': 'plus-circle',
    #             'update': 'edit',
    #             'delete': 'trash-alt'
    #         }
    #
    #         color_map = {
    #             'login': '#3498db',
    #             'logout': '#95a5a6',
    #             'upload': '#9b59b6',
    #             'download': '#1abc9c',
    #             'create': '#2ecc71',
    #             'update': '#f39c12',
    #             'delete': '#e74c3c'
    #         }
    #
    #         for act in db_activities:
    #             # 计算相对时间
    #             now = datetime.now()
    #             diff = now - act['created_at']
    #             minutes = diff.total_seconds() / 60
    #
    #             if minutes < 60:
    #                 time_str = f"{int(minutes)}分钟前"
    #             else:
    #                 hours = minutes / 60
    #                 time_str = f"{int(hours)}小时前"
    #
    #             activities.append({
    #                 "icon": icon_map.get(act['action'], 'info-circle'),
    #                 "color": color_map.get(act['action'], '#95a5a6'),
    #                 "text": act['description'] or f"用户 {act.get('username', '未知')} 执行了 {act['action']} 操作",
    #                 "time": time_str
    #             })
    #
    #         return activities
    # except Exception as e:
    #     print(f"数据库查询失败: {e}")

    # 模拟数据
    activities = [
        {"icon": "user-plus", "color": "#3498db", "text": "新用户 '李四' 注册了账户", "time": "10分钟前"},
        {"icon": "shopping-cart", "color": "#2ecc71", "text": "订单 #2847 已完成支付", "time": "1小时前"},
        {"icon": "exclamation-triangle", "color": "#e74c3c", "text": "系统检测到异常登录尝试", "time": "3小时前"},
        {"icon": "cloud-upload-alt", "color": "#9b59b6", "text": "数据备份任务已完成", "time": "5小时前"}
    ]
    return activities


# 获取首页菜单的数据
def get_menu_data(user_id=None):
    """
    获取菜单数据
    如果传入 user_id，根据用户部门权限返回菜单
    否则返回完整菜单（用于管理员设置）
    """
    try:
        from app.models_menu import Menu
        from app.models_auth import User
        
        # 如果有用户ID，获取用户部门权限
        if user_id:
            user = User.get_by_id(user_id)
            
            # 检查是否是超级管理员（role_code 为 super_admin 或角色名为 admin）
            from app.models_auth import UserRole
            roles = UserRole.get_user_roles(user_id)
            is_super_admin = any(role.get('name') in ['admin', 'super_admin'] for role in roles)
            
            if is_super_admin:
                # 超级管理员显示所有菜单
                menu_hierarchy = Menu.get_menu_hierarchy() or get_default_user_menus()
            elif user and user.get('dept_id'):
                # 普通用户按部门权限显示菜单
                menu_hierarchy = Menu.get_menu_hierarchy_by_dept(user['dept_id']) or get_default_user_menus()
            else:
                # 没有部门的用户，返回基础菜单
                menu_hierarchy = get_default_user_menus()
        else:
            # 没有用户ID，返回完整菜单
            menu_hierarchy = Menu.get_menu_hierarchy() or get_default_user_menus()
        
        # 转换数据库菜单数据为前端所需格式
        menus = []
        for menu in menu_hierarchy:
            menu_data = {
                "id": str(menu['id']),
                "name": menu['name'],
                "icon": menu['icon'] or 'circle',
                "url": menu['url'] or '#',
                "submenus": []
            }
            
            if menu.get('submenus'):
                for submenu in menu['submenus']:
                    menu_data['submenus'].append({
                        "name": submenu['name'],
                        "url": submenu['url'],
                        "params": {}
                    })
            
            menus.append(menu_data)
        
        return menus
    except Exception as e:
        print(f"获取菜单失败: {e}")
        # 出错时返回默认菜单
        return get_default_user_menus()


def get_default_user_menus():
    """获取普通用户默认菜单（数据库格式）"""
    return [
        {
            'id': 1,
            'name': '首页概览',
            'icon': 'home',
            'url': '/dashboard',
            'parent_id': 0,
            'sort_order': 1,
            'status': 1,
            'submenus': []
        },
        {
            'id': 2,
            'name': '任务工单',
            'icon': 'clipboard-list',
            'url': '/tasks',
            'parent_id': 0,
            'sort_order': 2,
            'status': 1,
            'submenus': [
                {
                    'id': 21,
                    'name': '任务列表',
                    'icon': 'list',
                    'url': '/tasks',
                    'parent_id': 2,
                    'sort_order': 1,
                    'status': 1
                },
                {
                    'id': 22,
                    'name': '优化建议',
                    'icon': 'lightbulb',
                    'url': '/improvements',
                    'parent_id': 2,
                    'sort_order': 2,
                    'status': 1
                }
            ]
        },
        {
            'id': 3,
            'name': '个人中心',
            'icon': 'user',
            'url': '#',
            'parent_id': 0,
            'sort_order': 100,
            'status': 1,
            'submenus': [
                {
                    'id': 31,
                    'name': '个人信息',
                    'icon': 'user-circle',
                    'url': '/auth/profile',
                    'parent_id': 3,
                    'sort_order': 1,
                    'status': 1
                },
                {
                    'id': 32,
                    'name': '修改密码',
                    'icon': 'key',
                    'url': '/auth/change-password',
                    'parent_id': 3,
                    'sort_order': 2,
                    'status': 1
                }
            ]
        }
    ]


# 功能模块1的模拟数据
def get_function1_data():
    return {
        "title": "功能模块1 - 数据管理",
        "description": "这是一个用于管理系统中各类数据的功能模块",
        "stats": {
            "total_items": 1247,
            "active_items": 893,
            "pending_review": 154,
            "last_updated": "2023-10-26"
        },
        "recent_operations": [
            {"id": 1001, "type": "新增", "item": "用户数据", "time": "10分钟前", "user": "管理员"},
            {"id": 1002, "type": "修改", "item": "产品信息", "time": "25分钟前", "user": "张三"},
            {"id": 1003, "type": "删除", "item": "过期记录", "time": "1小时前", "user": "李四"},
            {"id": 1004, "type": "导入", "item": "批量数据", "time": "2小时前", "user": "王五"}
        ]
    }
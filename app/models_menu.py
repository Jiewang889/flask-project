"""
菜单权限相关的数据模型
"""
from flask import current_app
import pymysql


def get_db():
    """获取数据库连接"""
    return current_app.mysql


def get_dict_cursor():
    """获取字典格式的游标"""
    return get_db().cursor(pymysql.cursors.DictCursor)


class Menu:
    """菜单模型"""

    @staticmethod
    def get_all():
        """获取所有菜单"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_menu WHERE status = 1 ORDER BY parent_id, sort_order")
        menus = cursor.fetchall()
        cursor.close()
        return menus

    @staticmethod
    def get_menu_hierarchy():
        """获取菜单层级结构"""
        all_menus = Menu.get_all()
        
        # 先构建父菜单字典
        menu_dict = {}
        for menu in all_menus:
            menu['submenus'] = []
            menu_dict[menu['id']] = menu
        
        # 构建层级结构
        result = []
        for menu in all_menus:
            if menu['parent_id'] == 0:
                result.append(menu)
            else:
                if menu['parent_id'] in menu_dict:
                    menu_dict[menu['parent_id']]['submenus'].append(menu)
        
        return result

    @staticmethod
    def get_by_dept(dept_id):
        """根据部门ID获取有权限的菜单"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT m.* FROM sys_menu m
            JOIN sys_dept_menu dm ON m.id = dm.menu_id
            WHERE dm.dept_id = %s AND m.status = 1
            ORDER BY m.parent_id, m.sort_order
        """, (dept_id,))
        menus = cursor.fetchall()
        cursor.close()
        return menus

    @staticmethod
    def get_menu_hierarchy_by_dept(dept_id):
        """根据部门获取菜单层级结构"""
        dept_menus = Menu.get_by_dept(dept_id)
        
        # 获取所有有权限的菜单ID
        menu_ids = set(menu['id'] for menu in dept_menus)
        
        # 获取所有子菜单的父菜单ID
        parent_ids = set()
        for menu in dept_menus:
            if menu['parent_id'] > 0:
                parent_ids.add(menu['parent_id'])
        
        # 如果父菜单不在已获取的菜单中，需要补充获取
        missing_parent_ids = parent_ids - menu_ids
        if missing_parent_ids:
            cursor = get_dict_cursor()
            placeholders = ','.join(['%s'] * len(missing_parent_ids))
            cursor.execute(f"""
                SELECT * FROM sys_menu 
                WHERE id IN ({placeholders}) AND status = 1
            """, tuple(missing_parent_ids))
            parent_menus = cursor.fetchall()
            cursor.close()
            dept_menus.extend(parent_menus)
        
        # 先构建菜单字典
        menu_dict = {}
        for menu in dept_menus:
            menu['submenus'] = []
            menu_dict[menu['id']] = menu
        
        # 构建层级结构
        result = []
        for menu in dept_menus:
            if menu['parent_id'] == 0:
                result.append(menu)
            else:
                if menu['parent_id'] in menu_dict:
                    menu_dict[menu['parent_id']]['submenus'].append(menu)
        
        return result

    @staticmethod
    def get_by_id(menu_id):
        """根据ID获取菜单"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_menu WHERE id = %s", (menu_id,))
        result = cursor.fetchone()
        cursor.close()
        return result

    @staticmethod
    def create(name, icon=None, url=None, parent_id=0, sort_order=0):
        """创建菜单"""
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT INTO sys_menu (name, icon, url, parent_id, sort_order)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, icon, url, parent_id, sort_order))
        get_db().commit()
        menu_id = cursor.lastrowid
        cursor.close()
        return menu_id

    @staticmethod
    def update(menu_id, data):
        """更新菜单"""
        cursor = get_dict_cursor()
        fields = []
        values = []

        if 'name' in data:
            fields.append('name = %s')
            values.append(data['name'])
        if 'icon' in data:
            fields.append('icon = %s')
            values.append(data['icon'])
        if 'url' in data:
            fields.append('url = %s')
            values.append(data['url'])
        if 'parent_id' in data:
            fields.append('parent_id = %s')
            values.append(data['parent_id'])
        if 'sort_order' in data:
            fields.append('sort_order = %s')
            values.append(data['sort_order'])
        if 'status' in data:
            fields.append('status = %s')
            values.append(data['status'])

        if fields:
            values.append(menu_id)
            cursor.execute(f"UPDATE sys_menu SET {', '.join(fields)} WHERE id = %s", tuple(values))
            get_db().commit()

        cursor.close()

    @staticmethod
    def delete(menu_id):
        """删除菜单"""
        cursor = get_dict_cursor()
        # 先删除关联的权限
        cursor.execute("DELETE FROM sys_dept_menu WHERE menu_id = %s", (menu_id,))
        # 再删除菜单
        cursor.execute("DELETE FROM sys_menu WHERE id = %s", (menu_id,))
        get_db().commit()
        cursor.close()


class DeptMenu:
    """部门菜单关联模型"""

    @staticmethod
    def get_dept_menus(dept_id):
        """获取部门的菜单ID列表"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT menu_id FROM sys_dept_menu WHERE dept_id = %s", (dept_id,))
        menu_ids = [row['menu_id'] for row in cursor.fetchall()]
        cursor.close()
        return menu_ids

    @staticmethod
    def assign(dept_id, menu_id):
        """为部门分配菜单"""
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT IGNORE INTO sys_dept_menu (dept_id, menu_id)
            VALUES (%s, %s)
        """, (dept_id, menu_id))
        get_db().commit()
        cursor.close()

    @staticmethod
    def remove(dept_id, menu_id):
        """移除部门的菜单"""
        cursor = get_dict_cursor()
        cursor.execute("""
            DELETE FROM sys_dept_menu 
            WHERE dept_id = %s AND menu_id = %s
        """, (dept_id, menu_id))
        get_db().commit()
        cursor.close()

    @staticmethod
    def set_dept_menus(dept_id, menu_ids):
        """设置部门的菜单（先清空再添加）"""
        cursor = get_dict_cursor()
        
        # 先删除原有的菜单
        cursor.execute("DELETE FROM sys_dept_menu WHERE dept_id = %s", (dept_id,))
        
        # 再添加新的菜单
        for menu_id in menu_ids:
            cursor.execute("""
                INSERT INTO sys_dept_menu (dept_id, menu_id)
                VALUES (%s, %s)
            """, (dept_id, menu_id))
        
        get_db().commit()
        cursor.close()

    @staticmethod
    def check_menu_permission(dept_id, menu_id):
        """检查部门是否有菜单权限"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM sys_dept_menu 
            WHERE dept_id = %s AND menu_id = %s
        """, (dept_id, menu_id))
        result = cursor.fetchone()['cnt'] > 0
        cursor.close()
        return result

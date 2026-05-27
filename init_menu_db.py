"""
菜单权限数据库初始化
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.models_auth import get_db, get_dict_cursor
from app.models_dept import Department
import pymysql


def init_menu_db():
    """初始化菜单和权限表"""
    app = create_app()
    
    with app.app_context():
        cursor = get_dict_cursor()
        
        try:
            # 创建菜单表
            print("创建菜单表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sys_menu (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL COMMENT '菜单名称',
                    icon VARCHAR(50) DEFAULT NULL COMMENT '菜单图标',
                    url VARCHAR(255) DEFAULT NULL COMMENT '菜单路由',
                    parent_id INT DEFAULT 0 COMMENT '父菜单ID',
                    sort_order INT DEFAULT 0 COMMENT '排序',
                    status TINYINT DEFAULT 1 COMMENT '状态: 0禁用 1启用',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_parent_id (parent_id),
                    INDEX idx_sort_order (sort_order)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统菜单表'
            """)
            
            # 创建部门菜单关联表
            print("创建部门菜单关联表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sys_dept_menu (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    dept_id INT NOT NULL COMMENT '部门ID',
                    menu_id INT NOT NULL COMMENT '菜单ID',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY uk_dept_menu (dept_id, menu_id),
                    INDEX idx_dept_id (dept_id),
                    INDEX idx_menu_id (menu_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='部门菜单关联表'
            """)
            
            get_db().commit()
            print("表创建成功！")
            
            # 检查是否已有菜单数据
            cursor.execute("SELECT COUNT(*) as cnt FROM sys_menu")
            count = cursor.fetchone()['cnt']
            
            if count == 0:
                print("初始化菜单数据...")
                init_menu_data(cursor)
            
            print("菜单权限数据库初始化完成！")
            
        except Exception as e:
            print(f"初始化失败: {e}")
            get_db().rollback()
            raise
        finally:
            cursor.close()


def init_menu_data(cursor):
    """初始化菜单数据"""
    # 插入一级菜单
    menus = [
        # (name, icon, url, parent_id, sort_order)
        ('首页概览', 'home', 'main.index', 0, 1),
        ('法务管理', 'check-circle', '#', 0, 2),
        ('数据监控平台', 'dollar-sign', '#', 0, 3),
        ('游戏截图', 'headset', '#', 0, 4),
        ('直播管理', 'box', '#', 0, 5),
        ('运营管理', 'chart-line', '#', 0, 6),
        ('任务工单', 'clipboard-list', 'task.get_tasks', 0, 7),
        ('个人中心', 'user', '#', 0, 8),
        ('系统管理', 'cog', '#', 0, 9),
    ]
    
    menu_ids = {}
    for menu in menus:
        cursor.execute("""
            INSERT INTO sys_menu (name, icon, url, parent_id, sort_order)
            VALUES (%s, %s, %s, %s, %s)
        """, menu)
        menu_ids[menu[0]] = cursor.lastrowid
    
    # 插入子菜单
    submenus = [
        # (parent_menu_name, name, url, sort_order)
        ('法务管理', '法务文件上传下载', 'main.fawu_susong', 1),
        ('法务管理', '功能模块2', 'main.function2', 2),
        ('法务管理', '功能模块3', 'main.function3', 3),
        ('数据监控平台', '回收价格调整记录', 'recycling.recycling_price_record', 1),
        ('游戏截图', '王者荣耀', 'main.game_screenshot', 1),
        ('游戏截图', '黑号管理', 'main.blackuser_management', 2),
        ('游戏截图', '功能模块3', 'main.function3', 3),
        ('直播管理', '直播数据配置', 'live.live_duration', 1),
        ('直播管理', '直播时长分析', 'live.live_analysis', 2),
        ('运营管理', '评论留存率审核', 'main.operation_retention', 1),
        ('运营管理', '文件导入', 'main.file_import', 2),
        ('任务工单', '任务列表', 'task.get_tasks', 1),
        ('任务工单', 'Bug管理', 'bug.get_bugs', 2),
        ('任务工单', '改进建议', 'improvement.get_improvements', 3),
        ('个人中心', '个人信息', 'auth.profile', 1),
        ('个人中心', '修改密码', 'auth.change_password_page', 2),
        ('系统管理', '菜单权限设置', 'permission.menu_settings', 1),
    ]
    
    for parent_name, name, url, sort_order in submenus:
        parent_id = menu_ids.get(parent_name)
        if parent_id:
            cursor.execute("""
                INSERT INTO sys_menu (name, icon, url, parent_id, sort_order)
                VALUES (%s, %s, %s, %s, %s)
            """, (name, None, url, parent_id, sort_order))
    
    # 初始化部门菜单权限（默认给所有部门分配所有菜单）
    cursor.execute("SELECT id FROM sys_dept")
    depts = cursor.fetchall()
    
    cursor.execute("SELECT id FROM sys_menu")
    menus = cursor.fetchall()
    
    for dept in depts:
        for menu in menus:
            cursor.execute("""
                INSERT IGNORE INTO sys_dept_menu (dept_id, menu_id)
                VALUES (%s, %s)
            """, (dept['id'], menu['id']))
    
    get_db().commit()
    print("菜单数据初始化完成！")


if __name__ == '__main__':
    init_menu_db()

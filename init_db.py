#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库初始化脚本
用于创建项目所需的表结构
"""

import pymysql
from config import Config


def init_database():
    """
    初始化数据库，创建所有必要的表
    """
    config = Config()
    
    try:
        # 连接数据库
        connection = pymysql.connect(
            host=config.MYSQL_HOST,
            port=config.MYSQL_PORT,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            charset=config.MYSQL_CHARSET,
            cursorclass=pymysql.cursors.DictCursor
        )
        
        cursor = connection.cursor()
        
        # 创建数据库（如果不存在）
        print(f"正在创建数据库 {config.MYSQL_DB}...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {config.MYSQL_DB} DEFAULT CHARACTER SET {config.MYSQL_CHARSET};")
        cursor.execute(f"USE {config.MYSQL_DB};")
        
        # 创建用户表
        print("正在创建 users 表...")
        create_users_table = """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            email VARCHAR(100) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) DEFAULT 'user',
            status TINYINT DEFAULT 1,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            last_login DATETIME DEFAULT NULL,
            INDEX idx_username (username),
            INDEX idx_email (email),
            INDEX idx_status (status)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        cursor.execute(create_users_table)
        
        # 创建活动记录表
        print("正在创建 activities 表...")
        create_activities_table = """
        CREATE TABLE IF NOT EXISTS activities (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            action VARCHAR(50) NOT NULL,
            description TEXT,
            ip_address VARCHAR(45),
            created_at DATETIME NOT NULL,
            INDEX idx_user_id (user_id),
            INDEX idx_action (action),
            INDEX idx_created_at (created_at),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        cursor.execute(create_activities_table)
        
        # 创建文件上传表
        print("正在创建 file_uploads 表...")
        create_file_uploads_table = """
        CREATE TABLE IF NOT EXISTS file_uploads (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            filename VARCHAR(255) NOT NULL,
            file_path VARCHAR(500) NOT NULL,
            file_type VARCHAR(50) NOT NULL,
            business_type VARCHAR(50) NOT NULL,
            file_size BIGINT NOT NULL,
            uploaded_at DATETIME NOT NULL,
            INDEX idx_user_id (user_id),
            INDEX idx_business_type (business_type),
            INDEX idx_uploaded_at (uploaded_at),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        cursor.execute(create_file_uploads_table)
        
        # 创建菜单表
        print("正在创建 menus 表...")
        create_menus_table = """
        CREATE TABLE IF NOT EXISTS menus (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            icon VARCHAR(50),
            url VARCHAR(200) NOT NULL,
            parent_id INT DEFAULT NULL,
            sort_order INT DEFAULT 0,
            is_active TINYINT DEFAULT 1,
            permission VARCHAR(100),
            INDEX idx_parent_id (parent_id),
            INDEX idx_sort_order (sort_order),
            INDEX idx_is_active (is_active),
            FOREIGN KEY (parent_id) REFERENCES menus(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        cursor.execute(create_menus_table)
        
        # 创建示例菜单数据
        print("正在插入示例菜单数据...")
        # 检查是否已有菜单数据
        cursor.execute("SELECT COUNT(*) as count FROM menus")
        if cursor.fetchone()['count'] == 0:
            # 插入顶级菜单
            top_menus = [
                ("首页概览", "home", "main.index", 1, 0),
                ("审核管理", "check-circle", "#", 1, 1),
                ("业务组管理", "dollar-sign", "#", 1, 2),
                ("客服管理", "headset", "#", 1, 3),
                ("产品管理", "box", "#", 1, 4),
                ("运营管理", "chart-line", "#", 1, 5)
            ]
            
            for menu in top_menus:
                cursor.execute(
                    "INSERT INTO menus (name, icon, url, is_active, sort_order) VALUES (%s, %s, %s, %s, %s)",
                    menu
                )
            
            # 插入子菜单
            # 获取顶级菜单ID
            cursor.execute("SELECT id, name FROM menus WHERE parent_id IS NULL")
            top_menu_ids = {menu['name']: menu['id'] for menu in cursor.fetchall()}
            
            # 审核管理子菜单
            audit_submenus = [
                ("功能模块1", "list", "main.function1", top_menu_ids['审核管理'], 1, 0),
                ("功能模块2", "grid", "main.function2", top_menu_ids['审核管理'], 1, 1),
                ("功能模块3", "clipboard", "main.function3", top_menu_ids['审核管理'], 1, 2)
            ]
            
            # 业务组管理子菜单
            business_submenus = [
                ("直播内容核查", "video", "main.function1", top_menu_ids['业务组管理'], 1, 0),
                ("视频内容核查", "play", "main.function2", top_menu_ids['业务组管理'], 1, 1),
                ("功能模块3", "list", "main.function3", top_menu_ids['业务组管理'], 1, 2)
            ]
            
            # 运营管理子菜单
            operation_submenus = [
                ("评论留存率审核", "chart-bar", "main.operation_retention", top_menu_ids['运营管理'], 1, 0),
                ("文件导入", "file-import", "main.export_excel", top_menu_ids['运营管理'], 1, 1)
            ]
            
            # 插入所有子菜单
            for submenu in audit_submenus + business_submenus + operation_submenus:
                cursor.execute(
                    "INSERT INTO menus (name, icon, url, parent_id, is_active, sort_order) VALUES (%s, %s, %s, %s, %s, %s)",
                    submenu
                )
        
        # 提交更改
        connection.commit()
        print("数据库初始化完成！")
        
    except Exception as e:
        print(f"数据库初始化失败: {e}")
        if 'connection' in locals():
            connection.rollback()
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals():
            connection.close()


if __name__ == "__main__":
    print("开始初始化数据库...")
    init_database()
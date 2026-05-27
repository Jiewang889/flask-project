from app.models_auth import get_db, get_dict_cursor
from datetime import datetime


class AuditLog:
    """审计日志模型"""
    
    @staticmethod
    def ensure_table_exists():
        """确保审计日志表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT COMMENT '操作人ID',
                username VARCHAR(100) COMMENT '操作人用户名',
                action VARCHAR(50) COMMENT '操作类型: create, update, delete, view, login, logout',
                module VARCHAR(50) COMMENT '操作模块: task, bug, improvement, comment, user, dept',
                target_id INT DEFAULT NULL COMMENT '目标记录ID',
                target_name VARCHAR(500) DEFAULT NULL COMMENT '目标名称/描述',
                old_data TEXT DEFAULT NULL COMMENT '修改前数据(JSON)',
                new_data TEXT DEFAULT NULL COMMENT '修改后数据(JSON)',
                ip_address VARCHAR(50) DEFAULT NULL COMMENT '客户端IP',
                user_agent TEXT DEFAULT NULL COMMENT '用户代理',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user (user_id),
                INDEX idx_action (action),
                INDEX idx_module (module),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审计日志表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def log(user_id, username, action, module, target_id=None, target_name=None, 
            old_data=None, new_data=None, ip_address=None, user_agent=None):
        """记录审计日志"""
        AuditLog.ensure_table_exists()
        cursor = get_db().cursor()
        
        import json
        old_data_json = json.dumps(old_data, ensure_ascii=False) if old_data else None
        new_data_json = json.dumps(new_data, ensure_ascii=False) if new_data else None
        
        cursor.execute("""
            INSERT INTO audit_logs 
            (user_id, username, action, module, target_id, target_name, 
             old_data, new_data, ip_address, user_agent)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (user_id, username, action, module, target_id, target_name,
              old_data_json, new_data_json, ip_address, user_agent))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_all(page=1, per_page=20, user_id=None, module=None, action=None, start_time=None, end_time=None):
        """分页获取审计日志"""
        AuditLog.ensure_table_exists()
        cursor = get_dict_cursor()
        
        query = """
            SELECT * FROM audit_logs 
            WHERE 1=1
        """
        params = []
        
        if user_id:
            query += " AND user_id = %s"
            params.append(user_id)
        if module:
            query += " AND module = %s"
            params.append(module)
        if action:
            query += " AND action = %s"
            params.append(action)
        if start_time:
            query += " AND created_at >= %s"
            params.append(start_time)
        if end_time:
            query += " AND created_at <= %s"
            params.append(end_time)
        
        query += " ORDER BY created_at DESC"
        
        offset = (page - 1) * per_page
        cursor.execute(query + " LIMIT %s, %s", tuple(params) + (offset, per_page))
        logs = cursor.fetchall()
        
        cursor.execute("SELECT COUNT(*) as count FROM audit_logs WHERE 1=1" + 
                      (" AND user_id = %s" if user_id else "") +
                      (" AND module = %s" if module else "") +
                      (" AND action = %s" if action else "") +
                      (" AND created_at >= %s" if start_time else "") +
                      (" AND created_at <= %s" if end_time else ""), params)
        total = cursor.fetchone()['count']
        
        cursor.close()
        return logs, total
    
    @staticmethod
    def get_summary():
        """获取审计日志统计"""
        AuditLog.ensure_table_exists()
        cursor = get_dict_cursor()
        
        cursor.execute("SELECT COUNT(*) as total FROM audit_logs")
        total = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as today FROM audit_logs WHERE DATE(created_at) = CURDATE()")
        today = cursor.fetchone()['today']
        
        cursor.execute("""
            SELECT action, COUNT(*) as count 
            FROM audit_logs 
            GROUP BY action 
            ORDER BY count DESC
        """)
        action_stats = cursor.fetchall()
        
        cursor.execute("""
            SELECT module, COUNT(*) as count 
            FROM audit_logs 
            GROUP BY module 
            ORDER BY count DESC
        """)
        module_stats = cursor.fetchall()
        
        cursor.close()
        
        return {
            "total": total,
            "today": today,
            "action_stats": action_stats,
            "module_stats": module_stats
        }
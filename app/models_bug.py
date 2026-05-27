"""
Bug管理相关模型 - 完整生命周期支持
"""
import pymysql
from datetime import datetime

from app.models_auth import get_db, get_dict_cursor


class Bug:
    """Bug模型 - 支持完整生命周期管理"""
    
    @staticmethod
    def ensure_table_exists():
        """确保bugs表存在，如果不存在则创建"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bugs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                task_id INT COMMENT '关联任务ID',
                title VARCHAR(200) NOT NULL COMMENT 'Bug标题',
                description TEXT COMMENT 'Bug描述',
                severity TINYINT DEFAULT 1 COMMENT '严重程度: 0-致命, 1-高, 2-中, 3-低',
                status TINYINT DEFAULT 0 COMMENT '状态: 0-待修复, 1-修复中, 2-已修复, 3-已关闭',
                reporter_id INT NOT NULL COMMENT '报告人ID',
                assignee_id INT DEFAULT NULL COMMENT '处理人ID',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                fixed_at DATETIME DEFAULT NULL COMMENT '修复时间',
                closed_at DATETIME DEFAULT NULL COMMENT '关闭时间',
                INDEX idx_task (task_id),
                INDEX idx_status (status),
                INDEX idx_severity (severity),
                INDEX idx_reporter (reporter_id),
                INDEX idx_assignee (assignee_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Bug表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def ensure_history_table_exists():
        """确保Bug状态流转历史表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bug_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                bug_id INT NOT NULL COMMENT 'BugID',
                old_status TINYINT COMMENT '原状态',
                new_status TINYINT NOT NULL COMMENT '新状态',
                action VARCHAR(50) NOT NULL COMMENT '操作动作',
                operator_id INT NOT NULL COMMENT '操作人ID',
                comment TEXT COMMENT '操作备注',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '操作时间',
                INDEX idx_bug_id (bug_id),
                INDEX idx_created_at (created_at),
                FOREIGN KEY (bug_id) REFERENCES bugs(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Bug状态流转历史表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def create(task_id, title, description, severity=1, reporter_id=None):
        """创建Bug"""
        Bug.ensure_table_exists()
        Bug.ensure_history_table_exists()
        
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT INTO bugs (task_id, title, description, severity, status, reporter_id, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (task_id, title, description, severity, 0, reporter_id, datetime.now()))
        get_db().commit()
        bug_id = cursor.lastrowid
        
        Bug._add_history(bug_id, None, 0, 'CREATE', reporter_id, 'Bug已创建')
        cursor.close()
        return bug_id
    
    @staticmethod
    def _add_history(bug_id, old_status, new_status, action, operator_id, comment=None):
        """添加状态流转历史记录"""
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT INTO bug_history (bug_id, old_status, new_status, action, operator_id, comment, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (bug_id, old_status, new_status, action, operator_id, comment, datetime.now()))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def assign(bug_id, assignee_id, operator_id, comment=None):
        """分配处理人"""
        bug = Bug.get_by_id(bug_id)
        if not bug:
            raise ValueError('Bug不存在')
        
        cursor = get_dict_cursor()
        cursor.execute("UPDATE bugs SET assignee_id = %s WHERE id = %s", (assignee_id, bug_id))
        get_db().commit()
        cursor.close()
        
        action_comment = f'分配给 {assignee_id}'
        if comment:
            action_comment += f' - {comment}'
        Bug._add_history(bug_id, bug['status'], bug['status'], 'ASSIGN', operator_id, action_comment)
    
    @staticmethod
    def start_fix(bug_id, operator_id, comment=None):
        """开始修复 - 待修复 -> 修复中"""
        bug = Bug.get_by_id(bug_id)
        if not bug:
            raise ValueError('Bug不存在')
        if bug['status'] != 0:
            raise ValueError('只能从待修复状态开始修复')
        
        cursor = get_dict_cursor()
        cursor.execute("UPDATE bugs SET status = 1 WHERE id = %s", (bug_id,))
        get_db().commit()
        cursor.close()
        
        action_comment = '开始修复'
        if comment:
            action_comment += f' - {comment}'
        Bug._add_history(bug_id, 0, 1, 'START_FIX', operator_id, action_comment)
    
    @staticmethod
    def complete_fix(bug_id, operator_id, comment=None):
        """完成修复 - 修复中 -> 已修复"""
        bug = Bug.get_by_id(bug_id)
        if not bug:
            raise ValueError('Bug不存在')
        if bug['status'] != 1:
            raise ValueError('只能从修复中状态完成修复')
        
        cursor = get_dict_cursor()
        cursor.execute("UPDATE bugs SET status = 2, fixed_at = %s WHERE id = %s", (datetime.now(), bug_id))
        get_db().commit()
        cursor.close()
        
        action_comment = '修复完成'
        if comment:
            action_comment += f' - {comment}'
        Bug._add_history(bug_id, 1, 2, 'COMPLETE_FIX', operator_id, action_comment)
    
    @staticmethod
    def close(bug_id, operator_id, comment=None):
        """关闭Bug - 已修复 -> 已关闭"""
        bug = Bug.get_by_id(bug_id)
        if not bug:
            raise ValueError('Bug不存在')
        if bug['status'] != 2:
            raise ValueError('只能从已修复状态关闭')
        
        cursor = get_dict_cursor()
        cursor.execute("UPDATE bugs SET status = 3, closed_at = %s WHERE id = %s", (datetime.now(), bug_id))
        get_db().commit()
        cursor.close()
        
        action_comment = 'Bug已关闭'
        if comment:
            action_comment += f' - {comment}'
        Bug._add_history(bug_id, 2, 3, 'CLOSE', operator_id, action_comment)
    
    @staticmethod
    def reopen(bug_id, operator_id, comment=None):
        """重新打开Bug - 已关闭 -> 待修复"""
        bug = Bug.get_by_id(bug_id)
        if not bug:
            raise ValueError('Bug不存在')
        if bug['status'] != 3:
            raise ValueError('只能从已关闭状态重新打开')
        
        cursor = get_dict_cursor()
        cursor.execute("UPDATE bugs SET status = 0, fixed_at = NULL, closed_at = NULL WHERE id = %s", (bug_id,))
        get_db().commit()
        cursor.close()
        
        action_comment = 'Bug已重新打开'
        if comment:
            action_comment += f' - {comment}'
        Bug._add_history(bug_id, 3, 0, 'REOPEN', operator_id, action_comment)
    
    @staticmethod
    def get_by_id(bug_id):
        """根据ID获取Bug"""
        Bug.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT b.*, r.username as reporter_name, r.real_name as reporter_real_name,
                   a.username as assignee_name, a.real_name as assignee_real_name,
                   t.description as task_desc
            FROM bugs b
            LEFT JOIN sys_user r ON b.reporter_id = r.id
            LEFT JOIN sys_user a ON b.assignee_id = a.id
            LEFT JOIN tasks t ON b.task_id = t.id
            WHERE b.id = %s
        """, (bug_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_history(bug_id):
        """获取Bug状态流转历史"""
        Bug.ensure_history_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT h.*, u.username as operator_name, u.real_name as operator_real_name
            FROM bug_history h
            LEFT JOIN sys_user u ON h.operator_id = u.id
            WHERE h.bug_id = %s
            ORDER BY h.created_at DESC
        """, (bug_id,))
        results = cursor.fetchall()
        cursor.close()
        return results
    
    @staticmethod
    def get_all(task_id=None, status=None, severity=None, page=1, per_page=20):
        """获取Bug列表"""
        Bug.ensure_table_exists()
        cursor = get_dict_cursor()
        query = """
            SELECT b.*, r.username as reporter_name, r.real_name as reporter_real_name,
                   a.username as assignee_name, a.real_name as assignee_real_name,
                   t.description as task_desc
            FROM bugs b
            LEFT JOIN sys_user r ON b.reporter_id = r.id
            LEFT JOIN sys_user a ON b.assignee_id = a.id
            LEFT JOIN tasks t ON b.task_id = t.id
            WHERE 1=1
        """
        params = []
        
        if task_id:
            query += " AND b.task_id = %s"
            params.append(task_id)
        if status is not None:
            query += " AND b.status = %s"
            params.append(status)
        if severity is not None:
            query += " AND b.severity = %s"
            params.append(severity)
        
        count_query = "SELECT COUNT(*) as total FROM bugs WHERE 1=1"
        count_params = []
        if task_id:
            count_query += " AND task_id = %s"
            count_params.append(task_id)
        if status is not None:
            count_query += " AND status = %s"
            count_params.append(status)
        if severity is not None:
            count_query += " AND severity = %s"
            count_params.append(severity)
        
        cursor.execute(count_query, count_params)
        count_result = cursor.fetchone()
        total = count_result['total'] if count_result else 0
        
        query += " ORDER BY b.severity ASC, b.created_at DESC LIMIT %s OFFSET %s"
        params.extend([per_page, (page - 1) * per_page])
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        
        results = Bug._attach_tags_to_bugs(results)
        
        return results, total
    
    @staticmethod
    def _attach_tags_to_bugs(bugs):
        """为Bug列表附加标签信息"""
        if not bugs:
            return bugs
        
        bug_ids = [bug['id'] for bug in bugs]
        placeholders = ','.join(['%s'] * len(bug_ids))
        
        cursor = get_dict_cursor()
        cursor.execute(f"""
            SELECT r.bug_id, t.id as tag_id, t.name, t.color
            FROM bug_tag_relations r
            JOIN bug_tags t ON r.tag_id = t.id
            WHERE r.bug_id IN ({placeholders})
            ORDER BY t.name
        """, bug_ids)
        
        tag_results = cursor.fetchall()
        cursor.close()
        
        tag_map = {}
        for tag in tag_results:
            bug_id = tag['bug_id']
            if bug_id not in tag_map:
                tag_map[bug_id] = []
            tag_map[bug_id].append({
                'id': tag['tag_id'],
                'name': tag['name'],
                'color': tag['color']
            })
        
        for bug in bugs:
            bug['tags'] = tag_map.get(bug['id'], [])
        
        return bugs
    
    @staticmethod
    def update(bug_id, data):
        """更新Bug信息"""
        cursor = get_dict_cursor()
        fields = []
        params = []
        
        if 'title' in data:
            fields.append("title = %s")
            params.append(data['title'])
        if 'description' in data:
            fields.append("description = %s")
            params.append(data['description'])
        if 'severity' in data:
            fields.append("severity = %s")
            params.append(data['severity'])
        if 'status' in data:
            fields.append("status = %s")
            params.append(data['status'])
            if data['status'] == 2:
                fields.append("fixed_at = %s")
                params.append(datetime.now())
            elif data['status'] == 3:
                fields.append("closed_at = %s")
                params.append(datetime.now())
        if 'assignee_id' in data:
            fields.append("assignee_id = %s")
            params.append(data['assignee_id'])
        
        if fields:
            query = "UPDATE bugs SET " + ", ".join(fields) + " WHERE id = %s"
            params.append(bug_id)
            cursor.execute(query, params)
            get_db().commit()
        
        cursor.close()
    
    @staticmethod
    def get_bugs_by_user(user_id, limit=5):
        """获取用户关联的Bug（报告或处理）"""
        Bug.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT b.*, t.description as task_desc, u.real_name as assignee_name
            FROM bugs b
            LEFT JOIN tasks t ON b.task_id = t.id
            LEFT JOIN sys_user u ON b.assignee_id = u.id
            WHERE b.reporter_id = %s OR b.assignee_id = %s
            ORDER BY b.created_at DESC
            LIMIT %s
        """, (user_id, user_id, limit))
        results = cursor.fetchall()
        cursor.close()
        return results
    
    @staticmethod
    def delete(bug_id):
        """删除Bug"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM bugs WHERE id = %s", (bug_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_summary():
        """获取Bug汇总统计"""
        Bug.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) as pending_count,
                SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) as fixing_count,
                SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) as fixed_count,
                SUM(CASE WHEN status = 3 THEN 1 ELSE 0 END) as closed_count,
                SUM(CASE WHEN severity = 0 THEN 1 ELSE 0 END) as critical_count,
                SUM(CASE WHEN severity = 1 THEN 1 ELSE 0 END) as high_count,
                SUM(CASE WHEN severity = 0 AND status != 3 THEN 1 ELSE 0 END) as critical_open_count
            FROM bugs
        """)
        result = cursor.fetchone()
        cursor.close()
        
        if result:
            return {
                'total': result['total'] or 0,
                'pending': result['pending_count'] or 0,
                'fixing': result['fixing_count'] or 0,
                'fixed': result['fixed_count'] or 0,
                'closed': result['closed_count'] or 0,
                'critical': result['critical_count'] or 0,
                'high': result['high_count'] or 0,
                'critical_open': result['critical_open_count'] or 0,
                'fix_rate': round((result['fixed_count'] or 0) / max(result['total'] or 1, 1) * 100, 1),
                'close_rate': round((result['closed_count'] or 0) / max(result['total'] or 1, 1) * 100, 1)
            }
        return {
            'total': 0,
            'pending': 0,
            'fixing': 0,
            'fixed': 0,
            'closed': 0,
            'critical': 0,
            'high': 0,
            'critical_open': 0,
            'fix_rate': 0,
            'close_rate': 0
        }
    
    @staticmethod
    def get_severity_text(severity):
        """获取严重程度文本"""
        severity_map = {
            0: '致命',
            1: '高',
            2: '中',
            3: '低'
        }
        return severity_map.get(severity, '未知')
    
    @staticmethod
    def get_severity_class(severity):
        """获取严重程度CSS类"""
        class_map = {
            0: 'severity-critical',
            1: 'severity-high',
            2: 'severity-medium',
            3: 'severity-low'
        }
        return class_map.get(severity, '')
    
    @staticmethod
    def get_status_text(status):
        """获取状态文本"""
        status_map = {
            0: '待修复',
            1: '修复中',
            2: '已修复',
            3: '已关闭'
        }
        return status_map.get(status, '未知')
    
    @staticmethod
    def get_status_class(status):
        """获取状态CSS类"""
        class_map = {
            0: 'pending',
            1: 'fixing',
            2: 'fixed',
            3: 'closed'
        }
        return class_map.get(status, '')
    
    @staticmethod
    def get_action_text(action):
        """获取操作动作文本"""
        action_map = {
            'CREATE': '创建',
            'ASSIGN': '分配',
            'START_FIX': '开始修复',
            'COMPLETE_FIX': '完成修复',
            'CLOSE': '关闭',
            'REOPEN': '重新打开',
            'UPDATE': '更新'
        }
        return action_map.get(action, action)
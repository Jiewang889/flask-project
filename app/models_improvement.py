"""
改进建议相关模型
"""
import pymysql
from datetime import datetime

from app.models_auth import get_db, get_dict_cursor


class Improvement:
    """改进建议模型"""
    
    @staticmethod
    def ensure_table_exists():
        """确保improvements表存在，如果不存在则创建"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS improvements (
                id INT AUTO_INCREMENT PRIMARY KEY,
                task_id INT COMMENT '关联任务ID',
                title VARCHAR(200) NOT NULL COMMENT '建议标题',
                description TEXT COMMENT '建议描述',
                category TINYINT DEFAULT 0 COMMENT '分类: 0-功能改进, 1-性能优化, 2-用户体验, 3-代码质量, 4-安全改进',
                status TINYINT DEFAULT 0 COMMENT '状态: 0-待评估, 1-已采纳, 2-已实施, 3-已拒绝',
                proposer_id INT NOT NULL COMMENT '提议人ID',
                assignee_id INT DEFAULT NULL COMMENT '负责人ID',
                attachment VARCHAR(1000) DEFAULT NULL COMMENT '附件路径，多个用逗号分隔',
                reject_reason TEXT DEFAULT NULL COMMENT '拒绝原因',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                implemented_at DATETIME DEFAULT NULL COMMENT '实施时间',
                INDEX idx_task (task_id),
                INDEX idx_status (status),
                INDEX idx_category (category),
                INDEX idx_proposer (proposer_id),
                INDEX idx_assignee (assignee_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='改进建议表';
        """)
        get_db().commit()
        
        # 确保attachment字段存在
        Improvement.ensure_attachment_column()
        
        # 确保reject_reason字段存在
        Improvement.ensure_reject_reason_column()
        
        # 创建历史记录表
        Improvement.ensure_history_table_exists()
        
        cursor.close()
    
    @staticmethod
    def ensure_attachment_column():
        """确保attachment字段存在，如果不存在则添加"""
        cursor = get_db().cursor()
        try:
            # 先检查字段是否存在
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = 'improvements' 
                AND column_name = 'attachment'
            """)
            result = cursor.fetchone()
            if result and result[0] == 0:
                # 字段不存在，添加字段
                cursor.execute("""
                    ALTER TABLE improvements ADD COLUMN attachment VARCHAR(1000) DEFAULT NULL COMMENT '附件路径，多个用逗号分隔'
                """)
                get_db().commit()
        except Exception as e:
            print(f"添加attachment字段时出错: {e}")
        finally:
            cursor.close()
    
    @staticmethod
    def ensure_reject_reason_column():
        """确保reject_reason字段存在，如果不存在则添加"""
        cursor = get_db().cursor()
        try:
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = 'improvements' 
                AND column_name = 'reject_reason'
            """)
            result = cursor.fetchone()
            if result and result[0] == 0:
                cursor.execute("""
                    ALTER TABLE improvements ADD COLUMN reject_reason TEXT DEFAULT NULL COMMENT '拒绝原因'
                """)
                get_db().commit()
        except Exception as e:
            print(f"添加reject_reason字段时出错: {e}")
        finally:
            cursor.close()
    
    @staticmethod
    def ensure_history_table_exists():
        """确保改进建议历史记录表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS improvement_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                imp_id INT NOT NULL COMMENT '关联改进建议ID',
                operator_id INT NOT NULL COMMENT '操作人ID',
                action VARCHAR(50) NOT NULL COMMENT '操作类型: create, update_status, update_assignee, update_content, reject',
                old_status TINYINT DEFAULT NULL COMMENT '原状态',
                new_status TINYINT DEFAULT NULL COMMENT '新状态',
                comment TEXT DEFAULT NULL COMMENT '操作备注/拒绝原因',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_imp_id (imp_id),
                INDEX idx_operator_id (operator_id),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='改进建议历史记录表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def add_history(imp_id, operator_id, action, old_status=None, new_status=None, comment=None):
        """添加历史记录"""
        cursor = get_db().cursor()
        cursor.execute("""
            INSERT INTO improvement_history (imp_id, operator_id, action, old_status, new_status, comment, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (imp_id, operator_id, action, old_status, new_status, comment, datetime.now()))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_history(imp_id):
        """获取改进建议的历史记录"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT h.*, u.real_name as operator_name, u.username as operator_username
            FROM improvement_history h
            LEFT JOIN sys_user u ON h.operator_id = u.id
            WHERE h.imp_id = %s
            ORDER BY h.created_at DESC
        """, (imp_id,))
        history = cursor.fetchall()
        cursor.close()
        return history
    
    @staticmethod
    def create(task_id, title, description, category=0, proposer_id=None, attachment=None):
        """创建改进建议"""
        Improvement.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT INTO improvements (task_id, title, description, category, status, proposer_id, attachment, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (task_id, title, description, category, 0, proposer_id, attachment, datetime.now()))
        get_db().commit()
        imp_id = cursor.lastrowid
        cursor.close()
        
        # 添加创建历史记录
        if proposer_id:
            Improvement.add_history(
                imp_id=imp_id,
                operator_id=proposer_id,
                action='create',
                old_status=None,
                new_status=0,
                comment=None
            )
        
        return imp_id
    
    @staticmethod
    def get_by_id(imp_id):
        """根据ID获取改进建议"""
        Improvement.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT i.*, p.username as proposer_name, p.real_name as proposer_real_name,
                   a.username as assignee_name, a.real_name as assignee_real_name,
                   t.description as task_desc
            FROM improvements i
            LEFT JOIN sys_user p ON i.proposer_id = p.id
            LEFT JOIN sys_user a ON i.assignee_id = a.id
            LEFT JOIN tasks t ON i.task_id = t.id
            WHERE i.id = %s
        """, (imp_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_all(task_id=None, status=None, category=None, page=1, per_page=20):
        """获取改进建议列表"""
        Improvement.ensure_table_exists()
        cursor = get_dict_cursor()
        query = """
            SELECT i.*, p.username as proposer_name, p.real_name as proposer_real_name,
                   a.username as assignee_name, a.real_name as assignee_real_name,
                   t.description as task_desc
            FROM improvements i
            LEFT JOIN sys_user p ON i.proposer_id = p.id
            LEFT JOIN sys_user a ON i.assignee_id = a.id
            LEFT JOIN tasks t ON i.task_id = t.id
            WHERE 1=1
        """
        params = []
        
        if task_id:
            query += " AND i.task_id = %s"
            params.append(task_id)
        if status is not None:
            query += " AND i.status = %s"
            params.append(status)
        if category is not None:
            query += " AND i.category = %s"
            params.append(category)
        
        # 统计总数
        count_query = "SELECT COUNT(*) as total FROM improvements WHERE 1=1"
        count_params = []
        if task_id:
            count_query += " AND task_id = %s"
            count_params.append(task_id)
        if status is not None:
            count_query += " AND status = %s"
            count_params.append(status)
        if category is not None:
            count_query += " AND category = %s"
            count_params.append(category)
        
        cursor.execute(count_query, count_params)
        count_result = cursor.fetchone()
        total = count_result['total'] if count_result else 0
        
        # 分页查询
        query += " ORDER BY i.created_at DESC LIMIT %s OFFSET %s"
        params.extend([per_page, (page - 1) * per_page])
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        
        return results, total
    
    @staticmethod
    def update(imp_id, data, operator_id=None):
        """更新改进建议"""
        # 获取原始数据用于记录历史
        original_imp = Improvement.get_by_id(imp_id)
        old_status = original_imp.get('status') if original_imp else None
        
        cursor = get_dict_cursor()
        fields = []
        params = []
        action = 'update_content'
        comment = None
        
        if 'title' in data:
            fields.append("title = %s")
            params.append(data['title'])
        if 'description' in data:
            fields.append("description = %s")
            params.append(data['description'])
        if 'category' in data:
            fields.append("category = %s")
            params.append(data['category'])
        if 'status' in data:
            fields.append("status = %s")
            params.append(data['status'])
            if data['status'] == 2:
                fields.append("implemented_at = %s")
                params.append(datetime.now())
            elif data['status'] == 3:
                action = 'reject'
                # 添加拒绝原因
                if 'reject_reason' in data:
                    fields.append("reject_reason = %s")
                    params.append(data['reject_reason'])
                    comment = data['reject_reason']
            else:
                action = 'update_status'
        if 'assignee_id' in data:
            fields.append("assignee_id = %s")
            params.append(data['assignee_id'])
            if 'status' not in data:
                action = 'update_assignee'
        if 'attachment' in data:
            fields.append("attachment = %s")
            params.append(data['attachment'])
        if 'reject_reason' in data and 'status' not in data:
            fields.append("reject_reason = %s")
            params.append(data['reject_reason'])
        
        if fields:
            query = "UPDATE improvements SET " + ", ".join(fields) + " WHERE id = %s"
            params.append(imp_id)
            cursor.execute(query, params)
            get_db().commit()
            
            # 添加历史记录
            if operator_id:
                new_status = data.get('status', old_status)
                Improvement.add_history(
                    imp_id=imp_id,
                    operator_id=operator_id,
                    action=action,
                    old_status=old_status,
                    new_status=new_status,
                    comment=comment
                )
        
        cursor.close()
    
    @staticmethod
    def delete(imp_id):
        """删除改进建议"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM improvements WHERE id = %s", (imp_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_summary():
        """获取改进建议汇总统计"""
        Improvement.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) as pending_count,
                SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) as accepted_count,
                SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) as implemented_count,
                SUM(CASE WHEN status = 3 THEN 1 ELSE 0 END) as rejected_count,
                SUM(CASE WHEN category = 0 THEN 1 ELSE 0 END) as feature_count,
                SUM(CASE WHEN category = 1 THEN 1 ELSE 0 END) as performance_count
            FROM improvements
        """)
        result = cursor.fetchone()
        cursor.close()
        
        if result:
            return {
                'total': result['total'] or 0,
                'pending': result['pending_count'] or 0,
                'accepted': result['accepted_count'] or 0,
                'implemented': result['implemented_count'] or 0,
                'rejected': result['rejected_count'] or 0,
                'feature': result['feature_count'] or 0,
                'performance': result['performance_count'] or 0,
                'implement_rate': round((result['implemented_count'] or 0) / max(result['total'] or 1, 1) * 100, 1)
            }
        return {
            'total': 0,
            'pending': 0,
            'accepted': 0,
            'implemented': 0,
            'rejected': 0,
            'feature': 0,
            'performance': 0,
            'implement_rate': 0
        }
    
    @staticmethod
    def get_category_text(category):
        """获取分类文本"""
        category_map = {
            0: '功能改进',
            1: '性能优化',
            2: '用户体验',
            3: '代码质量',
            4: '安全改进'
        }
        return category_map.get(category, '其他')
    
    @staticmethod
    def get_category_class(category):
        """获取分类CSS类"""
        class_map = {
            0: 'category-feature',
            1: 'category-performance',
            2: 'category-ux',
            3: 'category-code',
            4: 'category-security'
        }
        return class_map.get(category, '')
    
    @staticmethod
    def get_status_text(status):
        """获取状态文本"""
        status_map = {
            0: '待评估',
            1: '已采纳',
            2: '已实施',
            3: '已拒绝'
        }
        return status_map.get(status, '未知')
    
    @staticmethod
    def get_status_class(status):
        """获取状态CSS类"""
        class_map = {
            0: 'pending',
            1: 'accepted',
            2: 'implemented',
            3: 'rejected'
        }
        return class_map.get(status, '')
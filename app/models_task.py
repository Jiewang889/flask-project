"""
任务工单相关模型
"""
import pymysql
import json
from flask import current_app
from datetime import datetime

from app.models_auth import get_db, get_dict_cursor


class Task:
    """任务工单模型"""
    
    @staticmethod
    def ensure_table_exists():
        """确保tasks表存在，如果不存在则创建"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INT AUTO_INCREMENT PRIMARY KEY,
                initiator_id INT NOT NULL COMMENT '发起人ID',
                dept_id INT NOT NULL COMMENT '部门ID',
                description TEXT NOT NULL COMMENT '任务描述',
                progress_report TEXT DEFAULT NULL COMMENT '进度汇报',
                assignee_id INT DEFAULT NULL COMMENT '承接人ID',
                status TINYINT DEFAULT 0 COMMENT '状态: 0-待承接, 1-已承接, 2-进行中, 3-优化中, 4-已完成, 5-已取消, 6-不承接',
                priority TINYINT DEFAULT 2 COMMENT '优先级: 0-紧急, 1-高, 2-中, 3-低',
                attachment VARCHAR(1000) DEFAULT NULL COMMENT '需求附件路径，多个用逗号分隔',
                delivery_attachment VARCHAR(1000) DEFAULT NULL COMMENT '交付文件路径，多个用逗号分隔',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                estimated_time DATETIME DEFAULT NULL COMMENT '预计完成时间',
                accept_time DATETIME DEFAULT NULL COMMENT '承接时间',
                completed_time DATETIME DEFAULT NULL COMMENT '完成时间',
                actual_delivery_time DATETIME DEFAULT NULL COMMENT '实际交付时间',
                budget_performance VARCHAR(100) DEFAULT NULL COMMENT '预算绩效',
                actual_performance VARCHAR(100) DEFAULT NULL COMMENT '实际绩效',
                maintenance_performance VARCHAR(100) DEFAULT NULL COMMENT '维护绩效',
                INDEX idx_initiator (initiator_id),
                INDEX idx_assignee (assignee_id),
                INDEX idx_status (status),
                INDEX idx_dept (dept_id),
                INDEX idx_priority (priority)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='任务工单表';
        """)
        get_db().commit()
        
        # 确保delivery_attachment字段存在
        Task.ensure_delivery_attachment_column()
        
        # 确保description字段存在
        Task.ensure_description_column()
        
        # 确保新字段存在
        Task.ensure_new_columns()
        
        cursor.close()
    
    @staticmethod
    def ensure_delivery_attachment_column():
        """确保delivery_attachment字段存在，如果不存在则添加"""
        cursor = get_db().cursor()
        try:
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = 'tasks' 
                AND column_name = 'delivery_attachment'
            """)
            result = cursor.fetchone()
            if result and result[0] == 0:
                cursor.execute("""
                    ALTER TABLE tasks ADD COLUMN delivery_attachment VARCHAR(1000) DEFAULT NULL COMMENT '交付文件路径，多个用逗号分隔'
                """)
                get_db().commit()
        except Exception as e:
            print(f"添加delivery_attachment字段时出错: {e}")
        finally:
            cursor.close()
    
    @staticmethod
    def ensure_description_column():
        """确保description字段存在，如果不存在则添加"""
        cursor = get_db().cursor()
        try:
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = 'tasks' 
                AND column_name = 'description'
            """)
            result = cursor.fetchone()
            if result and result[0] == 0:
                cursor.execute("""
                    ALTER TABLE tasks ADD COLUMN description TEXT NOT NULL COMMENT '任务描述' AFTER dept_id
                """)
                get_db().commit()
        except Exception as e:
            print(f"添加description字段时出错: {e}")
        finally:
            cursor.close()
    
    @staticmethod
    def ensure_new_columns():
        """确保新字段存在，如果不存在则添加"""
        cursor = get_db().cursor()
        new_columns = [
            ('actual_delivery_time', 'DATETIME DEFAULT NULL COMMENT \'实际交付时间\''),
            ('budget_performance', 'VARCHAR(100) DEFAULT NULL COMMENT \'预算绩效\''),
            ('actual_performance', 'VARCHAR(100) DEFAULT NULL COMMENT \'实际绩效\''),
            ('maintenance_performance', 'VARCHAR(100) DEFAULT NULL COMMENT \'维护绩效\''),
            ('requirement_confirm', 'VARCHAR(100) DEFAULT NULL COMMENT \'需求确认流程\'')
        ]
        try:
            for col_name, col_definition in new_columns:
                cursor.execute("""
                    SELECT COUNT(*) FROM information_schema.columns 
                    WHERE table_schema = DATABASE() 
                    AND table_name = 'tasks' 
                    AND column_name = %s
                """, (col_name,))
                result = cursor.fetchone()
                if result and result[0] == 0:
                    cursor.execute(f"ALTER TABLE tasks ADD COLUMN {col_name} {col_definition}")
                    get_db().commit()
                    print(f"添加字段 {col_name} 成功")
        except Exception as e:
            print(f"添加新字段时出错: {e}")
        finally:
            cursor.close()
    
    @staticmethod
    def add_priority_column():
        """如果priority字段不存在则添加"""
        cursor = get_db().cursor()
        try:
            cursor.execute("""
                ALTER TABLE tasks ADD COLUMN priority TINYINT DEFAULT 2 COMMENT '优先级: 0-紧急, 1-高, 2-中, 3-低'
            """)
            get_db().commit()
        except pymysql.err.OperationalError as e:
            if e.args[0] == 1060:
                pass
            else:
                raise
        finally:
            cursor.close()
    
    @staticmethod
    def add_progress_report_column():
        """如果progress_report字段不存在则添加"""
        cursor = get_db().cursor()
        try:
            cursor.execute("""
                ALTER TABLE tasks ADD COLUMN progress_report TEXT DEFAULT NULL COMMENT '进度汇报'
            """)
            get_db().commit()
        except pymysql.err.OperationalError as e:
            if e.args[0] == 1060:
                pass
            else:
                raise
        finally:
            cursor.close()
    
    @staticmethod
    def add_attachment_column():
        """如果attachment字段不存在则添加"""
        cursor = get_db().cursor()
        try:
            cursor.execute("""
                ALTER TABLE tasks ADD COLUMN attachment VARCHAR(1000) DEFAULT NULL COMMENT '附件路径'
            """)
            get_db().commit()
        except pymysql.err.OperationalError as e:
            if e.args[0] == 1060:
                pass
            else:
                raise
        finally:
            cursor.close()
    
    @staticmethod
    def create(initiator_id, dept_id, description, assignee_id=None, estimated_time=None, attachment=None, priority=2, requirement_confirm=None):
        """创建新任务"""
        Task.ensure_table_exists()
        Task.add_attachment_column()
        Task.add_priority_column()
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT INTO tasks (initiator_id, dept_id, description, assignee_id, 
                             status, created_at, estimated_time, attachment, priority, requirement_confirm)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (initiator_id, dept_id, description, assignee_id, 0, datetime.now(), estimated_time, attachment, priority, requirement_confirm))
        get_db().commit()
        task_id = cursor.lastrowid
        cursor.close()
        return task_id
    
    @staticmethod
    def get_by_id(task_id):
        """根据ID获取任务"""
        Task.ensure_table_exists()
        Task.add_attachment_column()
        Task.add_priority_column()
        Task.add_progress_report_column()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT t.*, i.username as initiator_name, i.real_name as initiator_real_name,
                   a.username as assignee_name, a.real_name as assignee_real_name,
                   d.name as dept_name
            FROM tasks t
            LEFT JOIN sys_user i ON t.initiator_id = i.id
            LEFT JOIN sys_user a ON t.assignee_id = a.id
            LEFT JOIN sys_dept d ON t.dept_id = d.id
            WHERE t.id = %s
        """, (task_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_all(status=None, initiator_id=None, assignee_id=None, dept_id=None, 
                accept_time_from=None, accept_time_to=None, priority=None,
                estimated_date=None, page=1, per_page=20, unassigned=False,
                initiator_name=None):
        """获取任务列表
        
        Args:
            unassigned: 如果为True，筛选未分配的任务（assignee_id为NULL）
            estimated_date: 筛选预计完成日期
            initiator_name: 发起人姓名（支持模糊搜索）
        """
        Task.ensure_table_exists()
        Task.add_attachment_column()
        Task.add_priority_column()
        Task.add_progress_report_column()
        cursor = get_dict_cursor()
        query = """
            SELECT t.*, i.username as initiator_name, i.real_name as initiator_real_name,
                   a.username as assignee_name, a.real_name as assignee_real_name,
                   d.name as dept_name
            FROM tasks t
            LEFT JOIN sys_user i ON t.initiator_id = i.id
            LEFT JOIN sys_user a ON t.assignee_id = a.id
            LEFT JOIN sys_dept d ON t.dept_id = d.id
            WHERE 1=1
        """
        params = []
        
        if status is not None:
            query += " AND t.status = %s"
            params.append(status)
        if initiator_id:
            query += " AND t.initiator_id = %s"
            params.append(initiator_id)
        if initiator_name:
            query += " AND (i.real_name LIKE %s OR i.username LIKE %s)"
            params.append(f"%{initiator_name}%")
            params.append(f"%{initiator_name}%")
        if unassigned:
            # 筛选未分配的任务
            query += " AND t.assignee_id IS NULL"
        elif assignee_id:
            query += " AND t.assignee_id = %s"
            params.append(assignee_id)
        if dept_id:
            query += " AND t.dept_id = %s"
            params.append(dept_id)
        if accept_time_from:
            query += " AND t.accept_time >= %s"
            params.append(accept_time_from)
        if accept_time_to:
            query += " AND t.accept_time <= %s"
            params.append(accept_time_to)
        if estimated_date:
            query += " AND DATE(t.estimated_time) = %s"
            params.append(estimated_date)
        if priority is not None:
            query += " AND t.priority = %s"
            params.append(priority)
        
        # 统计总数
        count_query = "SELECT COUNT(*) as total FROM tasks WHERE 1=1"
        count_params = []
        if status is not None:
            count_query += " AND status = %s"
            count_params.append(status)
        if initiator_id:
            count_query += " AND initiator_id = %s"
            count_params.append(initiator_id)
        if unassigned:
            count_query += " AND assignee_id IS NULL"
        elif assignee_id:
            count_query += " AND assignee_id = %s"
            count_params.append(assignee_id)
        if dept_id:
            count_query += " AND dept_id = %s"
            count_params.append(dept_id)
        if accept_time_from:
            count_query += " AND accept_time >= %s"
            count_params.append(accept_time_from)
        if accept_time_to:
            count_query += " AND accept_time <= %s"
            count_params.append(accept_time_to)
        if estimated_date:
            count_query += " AND DATE(t.estimated_time) = %s"
            count_params.append(estimated_date)
        if priority is not None:
            count_query += " AND priority = %s"
            count_params.append(priority)
        
        cursor.execute(count_query, count_params)
        count_result = cursor.fetchone()
        total = count_result['total'] if count_result else 0
        
        # 分页查询
        query += " ORDER BY t.priority ASC, t.created_at DESC LIMIT %s OFFSET %s"
        params.extend([per_page, (page - 1) * per_page])
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        
        return results, total
    
    @staticmethod
    def update(task_id, data, operator_id=None):
        """更新任务信息"""
        # 获取原始数据用于记录变更
        original_task = Task.get_by_id(task_id)
        
        cursor = get_dict_cursor()
        fields = []
        params = []
        
        # 字段名称映射
        field_name_map = {
            'dept_id': '部门',
            'description': '任务描述',
            'assignee_id': '承接人',
            'status': '任务状态',
            'estimated_time': '预计完成时间',
            'accept_time': '承接时间',
            'completed_time': '完成时间',
            'actual_delivery_time': '实际交付时间',
            'budget_performance': '预算绩效',
            'actual_performance': '实际绩效',
            'maintenance_performance': '维护绩效',
            'attachment': '需求附件',
            'delivery_attachment': '交付文件',
            'priority': '优先级',
            'progress_report': '进度汇报',
            'requirement_confirm': '需求确认流程'
        }
        
        # 状态映射
        status_map = {0: '待承接', 1: '已承接', 2: '进行中', 3: '优化中', 4: '已完成', 5: '已取消', 6: '不承接'}
        
        # 优先级映射
        priority_map = {0: '紧急', 1: '高', 2: '中', 3: '低'}
        
        # 记录变更的字段
        changes = []
        
        if 'dept_id' in data:
            fields.append("dept_id = %s")
            params.append(data['dept_id'])
            if original_task and str(original_task.get('dept_id')) != str(data['dept_id']):
                old_dept = original_task.get('dept_name', original_task.get('dept_id'))
                changes.append(('dept_id', str(old_dept), str(data['dept_id'])))
        if 'description' in data:
            fields.append("description = %s")
            params.append(data['description'])
            if original_task:
                old_desc_val = original_task.get('description') or ''
                new_desc_val = data.get('description') or ''
                # 只有值真正变化时才记录历史
                if old_desc_val != new_desc_val:
                    changes.append(('description', old_desc_val[:50], new_desc_val[:50]))
        if 'assignee_id' in data:
            fields.append("assignee_id = %s")
            params.append(data['assignee_id'])
            if original_task and str(original_task.get('assignee_id')) != str(data['assignee_id']):
                old_assignee = original_task.get('assignee_real_name') or original_task.get('assignee_name') or str(original_task.get('assignee_id') or '无')
                new_assignee_id = data['assignee_id']
                if new_assignee_id:
                    cursor.execute("SELECT real_name, username FROM sys_user WHERE id = %s", (new_assignee_id,))
                    new_user = cursor.fetchone()
                    if new_user:
                        new_assignee = new_user.get('real_name') or new_user.get('username') or str(new_assignee_id)
                    else:
                        new_assignee = str(new_assignee_id)
                else:
                    new_assignee = '无'
                changes.append(('assignee_id', str(old_assignee), str(new_assignee)))
        if 'status' in data:
            fields.append("status = %s")
            params.append(data['status'])
            if original_task and original_task.get('status') != data['status']:
                old_status = original_task.get('status')
                changes.append(('status', status_map.get(old_status, old_status), status_map.get(data['status'], data['status'])))
        if 'estimated_time' in data:
            fields.append("estimated_time = %s")
            params.append(data['estimated_time'])
            if original_task:
                # 统一日期格式进行比较（去除秒和T字符）
                old_time = str(original_task.get('estimated_time', '')).replace('T', ' ')[:16]
                new_time = str(data['estimated_time']).replace('T', ' ')[:16]
                if old_time != new_time:
                    changes.append(('estimated_time', str(original_task.get('estimated_time', '')), str(data['estimated_time'])))
        if 'accept_time' in data:
            fields.append("accept_time = %s")
            params.append(data['accept_time'])
            if original_task:
                old_time = str(original_task.get('accept_time', '')).replace('T', ' ')[:16]
                new_time = str(data['accept_time']).replace('T', ' ')[:16]
                if old_time != new_time:
                    changes.append(('accept_time', str(original_task.get('accept_time', '')), str(data['accept_time'])))
        if 'completed_time' in data:
            fields.append("completed_time = %s")
            params.append(data['completed_time'])
            if original_task:
                old_time = str(original_task.get('completed_time', '')).replace('T', ' ')[:16]
                new_time = str(data['completed_time']).replace('T', ' ')[:16]
                if old_time != new_time:
                    changes.append(('completed_time', str(original_task.get('completed_time', '')), str(data['completed_time'])))
        if 'actual_delivery_time' in data:
            fields.append("actual_delivery_time = %s")
            params.append(data['actual_delivery_time'])
            if original_task:
                old_time = str(original_task.get('actual_delivery_time', '')).replace('T', ' ')[:16]
                new_time = str(data['actual_delivery_time']).replace('T', ' ')[:16]
                if old_time != new_time:
                    changes.append(('actual_delivery_time', str(original_task.get('actual_delivery_time', '')), str(data['actual_delivery_time'])))
        if 'budget_performance' in data:
            fields.append("budget_performance = %s")
            params.append(data['budget_performance'])
            if original_task and str(original_task.get('budget_performance', '')) != str(data['budget_performance']):
                changes.append(('budget_performance', str(original_task.get('budget_performance', '')), str(data['budget_performance'])))
        if 'actual_performance' in data:
            fields.append("actual_performance = %s")
            params.append(data['actual_performance'])
            if original_task and str(original_task.get('actual_performance', '')) != str(data['actual_performance']):
                changes.append(('actual_performance', str(original_task.get('actual_performance', '')), str(data['actual_performance'])))
        if 'maintenance_performance' in data:
            fields.append("maintenance_performance = %s")
            params.append(data['maintenance_performance'])
            if original_task and str(original_task.get('maintenance_performance', '')) != str(data['maintenance_performance']):
                changes.append(('maintenance_performance', str(original_task.get('maintenance_performance', '')), str(data['maintenance_performance'])))
        if 'attachment' in data:
            fields.append("attachment = %s")
            params.append(data['attachment'])
            if original_task and str(original_task.get('attachment', '')) != str(data['attachment']):
                old_attach = original_task.get('attachment', '')
                old_count = len(old_attach.split(',')) if old_attach else 0
                new_count = len(data['attachment'].split(',')) if data['attachment'] else 0
                changes.append(('attachment', f'{old_count}个文件', f'{new_count}个文件'))
        if 'delivery_attachment' in data:
            fields.append("delivery_attachment = %s")
            params.append(data['delivery_attachment'])
            if original_task and str(original_task.get('delivery_attachment', '')) != str(data['delivery_attachment']):
                old_attach = original_task.get('delivery_attachment', '')
                old_count = len(old_attach.split(',')) if old_attach else 0
                new_count = len(data['delivery_attachment'].split(',')) if data['delivery_attachment'] else 0
                changes.append(('delivery_attachment', f'{old_count}个文件', f'{new_count}个文件'))
        if 'priority' in data:
            fields.append("priority = %s")
            params.append(data['priority'])
            if original_task and original_task.get('priority') != data['priority']:
                old_priority = original_task.get('priority')
                changes.append(('priority', priority_map.get(old_priority, old_priority), priority_map.get(data['priority'], data['priority'])))
        if 'progress_report' in data:
            fields.append("progress_report = %s")
            params.append(data['progress_report'])
            if original_task:
                old_report_val = original_task.get('progress_report') or ''
                new_report_val = data.get('progress_report') or ''
                # 只有值真正变化时才记录历史
                if old_report_val != new_report_val:
                    # 截断显示，但保留原始值（空字符串也会保留）
                    old_report = old_report_val[:30] if old_report_val else ''
                    new_report = new_report_val[:30] if new_report_val else ''
                    changes.append(('progress_report', old_report, new_report))
        if 'requirement_confirm' in data:
            fields.append("requirement_confirm = %s")
            params.append(data['requirement_confirm'])
            if original_task:
                old_confirm_val = original_task.get('requirement_confirm') or ''
                new_confirm_val = data.get('requirement_confirm') or ''
                # 只有值真正变化时才记录历史
                if old_confirm_val != new_confirm_val:
                    # 截断显示，但保留原始值（空字符串也会保留）
                    old_confirm = old_confirm_val[:30] if old_confirm_val else ''
                    new_confirm = new_confirm_val[:30] if new_confirm_val else ''
                    changes.append(('requirement_confirm', old_confirm, new_confirm))
        
        if fields:
            query = "UPDATE tasks SET " + ", ".join(fields) + " WHERE id = %s"
            params.append(task_id)
            cursor.execute(query, params)
            get_db().commit()
            
            # 添加详细历史记录
            if operator_id and changes and original_task:
                old_status = original_task.get('status')
                new_status = data.get('status', old_status)
                
                # 将所有字段变更合并成一条历史记录
                try:
                    # 将字段变更信息序列化为JSON格式
                    changes_json = []
                    for field_key, old_val, new_val in changes:
                        field_name = field_name_map.get(field_key, field_key)
                        changes_json.append({
                            'field_name': field_name,
                            'old_value': old_val,
                            'new_value': new_val
                        })
                    
                    Task.add_history(
                        task_id=task_id,
                        operator_id=operator_id,
                        action='update_field',
                        field_name='批量修改',
                        old_value=None,
                        new_value=json.dumps(changes_json),
                        old_status=old_status,
                        new_status=new_status
                    )
                except Exception as e:
                    print(f"添加历史记录失败: {e}")
        
        cursor.close()
    
    @staticmethod
    def ensure_history_table_exists():
        """确保任务历史记录表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                task_id INT NOT NULL COMMENT '关联任务ID',
                operator_id INT NOT NULL COMMENT '操作人ID',
                action VARCHAR(50) NOT NULL COMMENT '操作类型: create, update_status, update_assignee, update_content, update_priority, update_attachment, accept, complete, cancel',
                field_name VARCHAR(50) DEFAULT NULL COMMENT '修改的字段名',
                old_value TEXT DEFAULT NULL COMMENT '原值',
                new_value TEXT DEFAULT NULL COMMENT '新值',
                old_status TINYINT DEFAULT NULL COMMENT '原状态',
                new_status TINYINT DEFAULT NULL COMMENT '新状态',
                comment TEXT DEFAULT NULL COMMENT '操作备注',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_task_id (task_id),
                INDEX idx_operator_id (operator_id),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='任务历史记录表';
        """)
        get_db().commit()
        
        # 确保新字段存在
        Task.ensure_history_table_fields()
        
        cursor.close()
    
    @staticmethod
    def ensure_history_table_fields():
        """确保历史记录表的新字段存在"""
        cursor = get_db().cursor()
        try:
            # 检查并添加 field_name 字段
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = 'task_history' 
                AND column_name = 'field_name'
            """)
            result = cursor.fetchone()
            if result and result[0] == 0:
                cursor.execute("""
                    ALTER TABLE task_history ADD COLUMN field_name VARCHAR(50) DEFAULT NULL COMMENT '修改的字段名'
                """)
                get_db().commit()
            
            # 检查并添加 old_value 字段
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = 'task_history' 
                AND column_name = 'old_value'
            """)
            result = cursor.fetchone()
            if result and result[0] == 0:
                cursor.execute("""
                    ALTER TABLE task_history ADD COLUMN old_value TEXT DEFAULT NULL COMMENT '原值'
                """)
                get_db().commit()
            
            # 检查并添加 new_value 字段
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = 'task_history' 
                AND column_name = 'new_value'
            """)
            result = cursor.fetchone()
            if result and result[0] == 0:
                cursor.execute("""
                    ALTER TABLE task_history ADD COLUMN new_value TEXT DEFAULT NULL COMMENT '新值'
                """)
                get_db().commit()
        except Exception as e:
            print(f"添加历史记录字段时出错: {e}")
        finally:
            cursor.close()
    
    @staticmethod
    def add_history(task_id, operator_id, action, old_status=None, new_status=None, comment=None, field_name=None, old_value=None, new_value=None):
        """添加任务历史记录"""
        Task.ensure_history_table_exists()
        cursor = get_db().cursor()
        try:
            # 处理值：如果是 None 或空字符串，存储为 None，前端会显示为 '-'
            def process_value(val):
                if val is None or val == '':
                    return None
                return str(val)
            
            cursor.execute("""
                INSERT INTO task_history (task_id, operator_id, action, field_name, old_value, new_value, old_status, new_status, comment, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                task_id, 
                operator_id, 
                action, 
                field_name, 
                process_value(old_value), 
                process_value(new_value), 
                old_status, 
                new_status, 
                comment, 
                datetime.now()
            ))
            get_db().commit()
        except Exception as e:
            print(f"添加历史记录失败: {e}")
            # 不回滚，避免影响其他历史记录
            try:
                get_db().rollback()
            except:
                pass
        finally:
            cursor.close()
    
    @staticmethod
    def get_history(task_id):
        """获取任务的历史记录"""
        Task.ensure_history_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT h.*, u.real_name as operator_name, u.username as operator_username
            FROM task_history h
            LEFT JOIN sys_user u ON h.operator_id = u.id
            WHERE h.task_id = %s
            ORDER BY h.created_at DESC
        """, (task_id,))
        history = cursor.fetchall()
        cursor.close()
        
        # 将 datetime 对象转换为字符串
        for record in history:
            if isinstance(record.get('created_at'), datetime):
                record['created_at'] = record['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return history
    
    @staticmethod
    def delete(task_id):
        """删除任务"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_tasks_by_user(user_id, limit=5):
        """获取用户关联的任务（发起或承接）"""
        Task.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT t.*, d.name as dept_name, u.real_name as assignee_name
            FROM tasks t
            LEFT JOIN sys_dept d ON t.dept_id = d.id
            LEFT JOIN sys_user u ON t.assignee_id = u.id
            WHERE t.initiator_id = %s OR t.assignee_id = %s
            ORDER BY t.created_at DESC
            LIMIT %s
        """, (user_id, user_id, limit))
        results = cursor.fetchall()
        cursor.close()
        return results
    
    @staticmethod
    def get_summary():
        """获取任务汇总统计"""
        Task.ensure_table_exists()
        Task.add_attachment_column()
        Task.add_priority_column()
        Task.add_progress_report_column()
        
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) as pending_count,
                SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) as accepted_count,
                SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) as in_progress_count,
                SUM(CASE WHEN status = 3 THEN 1 ELSE 0 END) as optimizing_count,
                SUM(CASE WHEN status = 4 THEN 1 ELSE 0 END) as completed_count,
                SUM(CASE WHEN status = 5 THEN 1 ELSE 0 END) as cancelled_count,
                SUM(CASE WHEN status = 6 THEN 1 ELSE 0 END) as rejected_count,
                SUM(CASE WHEN progress_report IS NOT NULL AND progress_report != '' THEN 1 ELSE 0 END) as reported_count
            FROM tasks
        """)
        result = cursor.fetchone()
        cursor.close()
        
        if result:
            return {
                'total': result['total'] or 0,
                'pending': result['pending_count'] or 0,
                'accepted': result['accepted_count'] or 0,
                'in_progress': result['in_progress_count'] or 0,
                'optimizing': result['optimizing_count'] or 0,
                'completed': result['completed_count'] or 0,
                'cancelled': result['cancelled_count'] or 0,
                'rejected': result['rejected_count'] or 0,
                'reported': result['reported_count'] or 0,
                'completion_rate': round((result['completed_count'] or 0) / max(result['total'] or 1, 1) * 100, 1),
                'report_rate': round((result['reported_count'] or 0) / max(result['total'] or 1, 1) * 100, 1)
            }
        return {
            'total': 0,
            'pending': 0,
            'accepted': 0,
            'in_progress': 0,
            'optimizing': 0,
            'completed': 0,
            'cancelled': 0,
            'rejected': 0,
            'reported': 0,
            'completion_rate': 0,
            'report_rate': 0
        }
    
    @staticmethod
    def get_status_text(status):
        """获取状态文本"""
        status_map = {
            0: '待承接',
            1: '已承接',
            2: '进行中',
            3: '优化中',
            4: '已完成',
            5: '已取消',
            6: '不承接'
        }
        return status_map.get(status, '未知')
    
    @staticmethod
    def get_status_class(status):
        """获取状态对应的CSS类名"""
        class_map = {
            0: 'pending',
            1: 'accepted',
            2: 'in_progress',
            3: 'optimizing',
            4: 'completed',
            5: 'cancelled',
            6: 'rejected'
        }
        return class_map.get(status, '')
    
    @staticmethod
    def get_current_time():
        """获取当前时间"""
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    @staticmethod
    def get_priority_text(priority):
        """获取优先级文本"""
        priority_map = {
            0: '紧急',
            1: '高',
            2: '中',
            3: '低'
        }
        return priority_map.get(priority, '中')
    
    @staticmethod
    def get_priority_class(priority):
        """获取优先级对应的CSS类名"""
        class_map = {
            0: 'priority-urgent',
            1: 'priority-high',
            2: 'priority-medium',
            3: 'priority-low'
        }
        return class_map.get(priority, 'priority-medium')
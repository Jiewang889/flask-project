from app.models_auth import get_db, get_dict_cursor
from datetime import datetime


class Notification:
    """通知模型"""
    
    @staticmethod
    def ensure_table_exists():
        """确保通知表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL COMMENT '接收用户ID',
                type VARCHAR(50) COMMENT '通知类型: task_assigned, task_completed, bug_created, comment_added, system',
                title VARCHAR(200) NOT NULL COMMENT '通知标题',
                content TEXT COMMENT '通知内容',
                target_type VARCHAR(50) COMMENT '目标类型: task, bug, comment',
                target_id INT DEFAULT NULL COMMENT '目标ID',
                is_read TINYINT DEFAULT 0 COMMENT '是否已读: 0-未读, 1-已读',
                is_deleted TINYINT DEFAULT 0 COMMENT '是否已删除: 0-未删除, 1-已删除',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                read_at DATETIME DEFAULT NULL COMMENT '阅读时间',
                INDEX idx_user (user_id),
                INDEX idx_is_read (is_read),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='通知表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def create(user_id, type, title, content, target_type=None, target_id=None):
        """创建通知"""
        Notification.ensure_table_exists()
        cursor = get_db().cursor()
        cursor.execute("""
            INSERT INTO notifications 
            (user_id, type, title, content, target_type, target_id)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (user_id, type, title, content, target_type, target_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_by_user(user_id, page=1, per_page=20):
        """获取用户的通知"""
        Notification.ensure_table_exists()
        cursor = get_dict_cursor()
        
        offset = (page - 1) * per_page
        cursor.execute("""
            SELECT * FROM notifications 
            WHERE user_id = %s AND is_deleted = 0
            ORDER BY created_at DESC
            LIMIT %s, %s
        """, (user_id, offset, per_page))
        notifications = cursor.fetchall()
        
        cursor.execute("SELECT COUNT(*) as count FROM notifications WHERE user_id = %s AND is_deleted = 0", (user_id,))
        total = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as unread FROM notifications WHERE user_id = %s AND is_read = 0 AND is_deleted = 0", (user_id,))
        unread_count = cursor.fetchone()['unread']
        
        cursor.close()
        return notifications, total, unread_count
    
    @staticmethod
    def mark_as_read(notification_id):
        """标记通知为已读"""
        Notification.ensure_table_exists()
        cursor = get_db().cursor()
        cursor.execute("""
            UPDATE notifications 
            SET is_read = 1, read_at = NOW() 
            WHERE id = %s
        """, (notification_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def mark_all_as_read(user_id):
        """标记所有通知为已读"""
        Notification.ensure_table_exists()
        cursor = get_db().cursor()
        cursor.execute("""
            UPDATE notifications 
            SET is_read = 1, read_at = NOW() 
            WHERE user_id = %s AND is_read = 0
        """, (user_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def delete(notification_id):
        """删除通知（软删除）"""
        Notification.ensure_table_exists()
        cursor = get_db().cursor()
        cursor.execute("""
            UPDATE notifications 
            SET is_deleted = 1 
            WHERE id = %s
        """, (notification_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_unread_count(user_id):
        """获取未读通知数量"""
        Notification.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("SELECT COUNT(*) as count FROM notifications WHERE user_id = %s AND is_read = 0 AND is_deleted = 0", (user_id,))
        result = cursor.fetchone()
        cursor.close()
        return result['count'] if result else 0
    
    @staticmethod
    def send_task_assigned_notification(user_id, task_id, task_description, assigner_name):
        """发送任务分配通知"""
        title = '新任务分配'
        content = f'{assigner_name} 分配了新任务给您: {task_description[:50]}...'
        Notification.create(user_id, 'task_assigned', title, content, 'task', task_id)
    
    @staticmethod
    def send_task_completed_notification(user_id, task_id, task_description, completer_name):
        """发送任务完成通知"""
        title = '任务已完成'
        content = f'{completer_name} 完成了任务: {task_description[:50]}...'
        Notification.create(user_id, 'task_completed', title, content, 'task', task_id)
    
    @staticmethod
    def send_bug_created_notification(user_id, bug_id, bug_title):
        """发送Bug创建通知"""
        title = '新Bug报告'
        content = f'有新的Bug报告: {bug_title[:50]}...'
        Notification.create(user_id, 'bug_created', title, content, 'bug', bug_id)
    
    @staticmethod
    def send_comment_notification(user_id, task_id, task_description, commenter_name):
        """发送评论通知"""
        title = '新评论'
        content = f'{commenter_name} 在任务中添加了评论: {task_description[:50]}...'
        Notification.create(user_id, 'comment_added', title, content, 'comment', task_id)
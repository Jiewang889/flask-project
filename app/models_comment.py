"""
任务评论模型
"""
from datetime import datetime

from app.models_auth import get_db, get_dict_cursor


class Comment:
    """评论模型"""
    
    @staticmethod
    def ensure_table_exists():
        """确保comments表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                task_id INT NOT NULL COMMENT '关联任务ID',
                user_id INT NOT NULL COMMENT '评论人ID',
                content TEXT NOT NULL COMMENT '评论内容',
                reply_to INT DEFAULT NULL COMMENT '回复的评论ID',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                INDEX idx_task_id (task_id),
                INDEX idx_user_id (user_id),
                INDEX idx_reply_to (reply_to),
                INDEX idx_created_at (created_at),
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES sys_user(id) ON DELETE CASCADE,
                FOREIGN KEY (reply_to) REFERENCES comments(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='任务评论表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def create(task_id, user_id, content, reply_to=None):
        """创建评论"""
        Comment.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT INTO comments (task_id, user_id, content, reply_to, created_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (task_id, user_id, content, reply_to, datetime.now()))
        get_db().commit()
        comment_id = cursor.lastrowid
        cursor.close()
        return comment_id
    
    @staticmethod
    def get_by_id(comment_id):
        """根据ID获取评论"""
        Comment.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT c.*, u.username as user_name, u.real_name as user_real_name
            FROM comments c
            LEFT JOIN sys_user u ON c.user_id = u.id
            WHERE c.id = %s
        """, (comment_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_by_task(task_id, page=1, per_page=20):
        """获取任务的评论列表"""
        Comment.ensure_table_exists()
        cursor = get_dict_cursor()
        
        count_query = "SELECT COUNT(*) as total FROM comments WHERE task_id = %s"
        cursor.execute(count_query, (task_id,))
        count_result = cursor.fetchone()
        total = count_result['total'] if count_result else 0
        
        query = """
            SELECT c.*, u.username as user_name, u.real_name as user_real_name,
                   ru.username as reply_user_name, ru.real_name as reply_user_real_name
            FROM comments c
            LEFT JOIN sys_user u ON c.user_id = u.id
            LEFT JOIN comments rc ON c.reply_to = rc.id
            LEFT JOIN sys_user ru ON rc.user_id = ru.id
            WHERE c.task_id = %s
            ORDER BY c.created_at DESC
            LIMIT %s OFFSET %s
        """
        
        cursor.execute(query, (task_id, per_page, (page - 1) * per_page))
        results = cursor.fetchall()
        cursor.close()
        
        return results, total
    
    @staticmethod
    def update(comment_id, content):
        """更新评论"""
        cursor = get_dict_cursor()
        cursor.execute("UPDATE comments SET content = %s WHERE id = %s", (content, comment_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def delete(comment_id):
        """删除评论"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM comments WHERE id = %s", (comment_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_by_user(user_id, limit=5):
        """获取用户的评论"""
        Comment.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT c.*, t.description as task_desc
            FROM comments c
            LEFT JOIN tasks t ON c.task_id = t.id
            WHERE c.user_id = %s
            ORDER BY c.created_at DESC
            LIMIT %s
        """, (user_id, limit))
        results = cursor.fetchall()
        cursor.close()
        return list(results) if results else []
    
    @staticmethod
    def get_count_by_task(task_id):
        """获取任务的评论数量"""
        Comment.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("SELECT COUNT(*) as count FROM comments WHERE task_id = %s", (task_id,))
        result = cursor.fetchone()
        cursor.close()
        return result['count'] if result else 0
"""
Bug标签模型
"""
from app.models_auth import get_db, get_dict_cursor


class BugTag:
    """Bug标签模型"""
    
    @staticmethod
    def ensure_table_exists():
        """确保bug_tags表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bug_tags (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(50) NOT NULL COMMENT '标签名称',
                color VARCHAR(20) DEFAULT '#6b7280' COMMENT '标签颜色',
                description VARCHAR(200) DEFAULT NULL COMMENT '标签描述',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_name (name)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Bug标签表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def ensure_bug_tag_rel_table_exists():
        """确保bug_tag_relations关联表存在"""
        cursor = get_db().cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bug_tag_relations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                bug_id INT NOT NULL COMMENT 'BugID',
                tag_id INT NOT NULL COMMENT '标签ID',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_bug_id (bug_id),
                INDEX idx_tag_id (tag_id),
                UNIQUE KEY uk_bug_tag (bug_id, tag_id),
                FOREIGN KEY (bug_id) REFERENCES bugs(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES bug_tags(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Bug标签关联表';
        """)
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def create(name, color='#6b7280', description=None):
        """创建标签"""
        BugTag.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            INSERT INTO bug_tags (name, color, description)
            VALUES (%s, %s, %s)
        """, (name, color, description))
        get_db().commit()
        tag_id = cursor.lastrowid
        cursor.close()
        return tag_id
    
    @staticmethod
    def get_by_id(tag_id):
        """根据ID获取标签"""
        BugTag.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM bug_tags WHERE id = %s", (tag_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_all():
        """获取所有标签"""
        BugTag.ensure_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM bug_tags ORDER BY name")
        results = cursor.fetchall()
        cursor.close()
        return results
    
    @staticmethod
    def update(tag_id, data):
        """更新标签"""
        cursor = get_dict_cursor()
        fields = []
        params = []
        
        if 'name' in data:
            fields.append("name = %s")
            params.append(data['name'])
        if 'color' in data:
            fields.append("color = %s")
            params.append(data['color'])
        if 'description' in data:
            fields.append("description = %s")
            params.append(data['description'])
        
        if fields:
            query = "UPDATE bug_tags SET " + ", ".join(fields) + " WHERE id = %s"
            params.append(tag_id)
            cursor.execute(query, params)
            get_db().commit()
        
        cursor.close()
    
    @staticmethod
    def delete(tag_id):
        """删除标签"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM bug_tags WHERE id = %s", (tag_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def add_tags_to_bug(bug_id, tag_ids):
        """为Bug添加标签"""
        BugTag.ensure_bug_tag_rel_table_exists()
        cursor = get_dict_cursor()
        for tag_id in tag_ids:
            try:
                cursor.execute("""
                    INSERT IGNORE INTO bug_tag_relations (bug_id, tag_id)
                    VALUES (%s, %s)
                """, (bug_id, tag_id))
            except Exception:
                pass
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def remove_tags_from_bug(bug_id, tag_ids):
        """从Bug移除标签"""
        BugTag.ensure_bug_tag_rel_table_exists()
        cursor = get_dict_cursor()
        for tag_id in tag_ids:
            cursor.execute("""
                DELETE FROM bug_tag_relations WHERE bug_id = %s AND tag_id = %s
            """, (bug_id, tag_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def set_tags_for_bug(bug_id, tag_ids):
        """设置Bug的标签（先清空再添加）"""
        BugTag.ensure_bug_tag_rel_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM bug_tag_relations WHERE bug_id = %s", (bug_id,))
        for tag_id in tag_ids:
            cursor.execute("""
                INSERT INTO bug_tag_relations (bug_id, tag_id)
                VALUES (%s, %s)
            """, (bug_id, tag_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_tags_by_bug(bug_id):
        """获取Bug的所有标签"""
        BugTag.ensure_bug_tag_rel_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT t.* FROM bug_tags t
            JOIN bug_tag_relations r ON t.id = r.tag_id
            WHERE r.bug_id = %s
            ORDER BY t.name
        """, (bug_id,))
        results = cursor.fetchall()
        cursor.close()
        return results
    
    @staticmethod
    def get_bugs_by_tag(tag_id):
        """获取有指定标签的Bug"""
        BugTag.ensure_bug_tag_rel_table_exists()
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT b.* FROM bugs b
            JOIN bug_tag_relations r ON b.id = r.bug_id
            WHERE r.tag_id = %s
            ORDER BY b.created_at DESC
        """, (tag_id,))
        results = cursor.fetchall()
        cursor.close()
        return results
    
    @staticmethod
    def init_default_tags():
        """初始化默认标签"""
        BugTag.ensure_table_exists()
        default_tags = [
            {'name': '前端', 'color': '#3b82f6', 'description': '前端相关Bug'},
            {'name': '后端', 'color': '#10b981', 'description': '后端相关Bug'},
            {'name': '数据库', 'color': '#f59e0b', 'description': '数据库相关Bug'},
            {'name': 'UI', 'color': '#8b5cf6', 'description': '界面UI相关Bug'},
            {'name': '性能', 'color': '#ef4444', 'description': '性能相关Bug'},
            {'name': '兼容性', 'color': '#06b6d4', 'description': '浏览器兼容性Bug'},
            {'name': '安全', 'color': '#dc2626', 'description': '安全相关Bug'},
            {'name': '紧急', 'color': '#f43f5e', 'description': '紧急Bug'}
        ]
        
        cursor = get_dict_cursor()
        for tag in default_tags:
            cursor.execute("SELECT id FROM bug_tags WHERE name = %s", (tag['name'],))
            if not cursor.fetchone():
                cursor.execute("""
                    INSERT INTO bug_tags (name, color, description)
                    VALUES (%s, %s, %s)
                """, (tag['name'], tag['color'], tag['description']))
        get_db().commit()
        cursor.close()
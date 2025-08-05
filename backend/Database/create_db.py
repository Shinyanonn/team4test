"""
数据库创建和初始化模块
改进版本 - 包含安全性、错误处理和更好的数据库设计
"""
import hashlib
import os
import logging
from datetime import datetime
from Database.database import DatabaseManager
from Database.config import SALT_LENGTH, HASH_ITERATIONS

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatabaseCreator:
    """数据库创建和初始化类"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def hash_password(self, password: str, salt: bytes = None) -> tuple:
        """安全的密码哈希函数"""
        if salt is None:
            salt = os.urandom(SALT_LENGTH)
        
        hashed = hashlib.pbkdf2_hmac('sha256', 
                                   password.encode('utf-8'), 
                                   salt, 
                                   HASH_ITERATIONS)
        return salt, hashed
    
    def create_tables(self):
        """创建所有数据库表，包含外键约束"""
        logger.info("开始创建数据库表...")
        
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 启用外键约束
                cursor.execute("PRAGMA foreign_keys = ON")
                
                # 创建 user 表（先创建，因为其他表依赖它）
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash BLOB NOT NULL,
                    password_salt BLOB NOT NULL,
                    is_owner INTEGER DEFAULT 0 CHECK (is_owner IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """)
                
                # 创建 hotel 表
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS hotels (
                    hotel_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hotel_name TEXT NOT NULL,
                    address TEXT,
                    latitude REAL CHECK (latitude BETWEEN -90 AND 90),
                    longitude REAL CHECK (longitude BETWEEN -180 AND 180),
                    owner_id INTEGER,
                    is_open INTEGER DEFAULT 1 CHECK (is_open IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (owner_id) REFERENCES users (user_id) ON DELETE SET NULL
                )
                """)
                
                # 创建 comment 表
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS comments (
                    comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL CHECK (LENGTH(content) > 0 AND LENGTH(content) <= 500),
                    hotel_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    rating INTEGER CHECK (rating BETWEEN 1 AND 5),
                    is_positive INTEGER CHECK (is_positive IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (hotel_id) REFERENCES hotels (hotel_id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
                )
                """)
                
                # 创建索引以提高查询性能
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_hotel_owner ON hotels (owner_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_comment_hotel ON comments (hotel_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_comment_user ON comments (user_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_username ON users (username)")
                
                conn.commit()
                logger.info("数据库表创建成功")
                
        except Exception as e:
            logger.error(f"创建数据库表失败: {e}")
            raise
    
    def insert_test_data(self):
        """插入测试数据（使用加密密码）"""
        logger.info("开始插入测试数据...")
        
        try:
            # 创建测试用户
            alice_salt, alice_hash = self.hash_password("secure123")
            bob_salt, bob_hash = self.hash_password("owner456")
            
            # 插入用户
            alice_id = self.db_manager.execute_insert(
                "INSERT INTO users (username, password_hash, password_salt, is_owner) VALUES (?, ?, ?, ?)",
                ('Alice', alice_hash, alice_salt, 0)
            )
            
            bob_id = self.db_manager.execute_insert(
                "INSERT INTO users (username, password_hash, password_salt, is_owner) VALUES (?, ?, ?, ?)",
                ('Bob', bob_hash, bob_salt, 1)
            )
            
            # 插入酒店
            hotel1_id = self.db_manager.execute_insert(
                "INSERT INTO hotels (hotel_name, address, latitude, longitude, owner_id, is_open) VALUES (?, ?, ?, ?, ?, ?)",
                ('〇〇銭湯', '東京都渋谷区1-1-1', 35.6581, 139.7017, bob_id, 1)
            )
            
            hotel2_id = self.db_manager.execute_insert(
                "INSERT INTO hotels (hotel_name, address, latitude, longitude, owner_id, is_open) VALUES (?, ?, ?, ?, ?, ?)",
                ('△△ホテル', '東京都新宿区2-2-2', 35.6895, 139.6917, bob_id, 0)
            )
            
            # 插入评论
            self.db_manager.execute_insert(
                "INSERT INTO comments (content, hotel_id, user_id, rating, is_positive) VALUES (?, ?, ?, ?, ?)",
                ('お湯が熱くて気持ちいい！とても良い体験でした。', hotel1_id, alice_id, 5, 1)
            )
            
            self.db_manager.execute_insert(
                "INSERT INTO comments (content, hotel_id, user_id, rating, is_positive) VALUES (?, ?, ?, ?, ?)",
                ('混んでいて入れなかった。残念です。', hotel2_id, alice_id, 2, 0)
            )
            
            logger.info("测试数据插入成功")
            
        except Exception as e:
            logger.error(f"插入测试数据失败: {e}")
            raise
    
    def verify_database(self):
        """验证数据库是否正确创建"""
        logger.info("验证数据库结构...")
        
        try:
            # 检查表是否存在
            tables = ['users', 'hotels', 'comments']
            for table in tables:
                if not self.db_manager.table_exists(table):
                    raise Exception(f"表 {table} 不存在")
            
            # 检查数据是否插入
            user_count = self.db_manager.execute_query("SELECT COUNT(*) as count FROM users")[0]['count']
            hotel_count = self.db_manager.execute_query("SELECT COUNT(*) as count FROM hotels")[0]['count']
            comment_count = self.db_manager.execute_query("SELECT COUNT(*) as count FROM comments")[0]['count']
            
            logger.info(f"数据库验证成功: {user_count} 用户, {hotel_count} 酒店, {comment_count} 评论")
            
        except Exception as e:
            logger.error(f"数据库验证失败: {e}")
            raise

def main():
    """主函数"""
    try:
        creator = DatabaseCreator()
        
        # 创建表
        creator.create_tables()
        
        # 插入测试数据
        creator.insert_test_data()
        
        # 验证数据库
        creator.verify_database()
        
        print("✅ 数据库创建和初始化完成！")
        
    except Exception as e:
        print(f"❌ 数据库创建失败: {e}")
        logger.error(f"数据库创建失败: {e}")

if __name__ == "__main__":
    main()

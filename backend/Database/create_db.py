"""
データベース作成・初期化モジュール
改良版 - セキュリティ、エラーハンドリング、より良いデータベース設計を含む
"""
import hashlib
import os
import logging
from datetime import datetime
from Database.database import DatabaseManager
from Database.config import SALT_LENGTH, HASH_ITERATIONS

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatabaseCreator:
    """データベース作成・初期化クラス"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def hash_password(self, password: str, salt: bytes = None) -> tuple:
        """安全なパスワードハッシュ関数"""
        if salt is None:
            salt = os.urandom(SALT_LENGTH)
        
        hashed = hashlib.pbkdf2_hmac('sha256', 
                                   password.encode('utf-8'), 
                                   salt, 
                                   HASH_ITERATIONS)
        return salt, hashed
    
    def create_tables(self):
        """全てのデータベーステーブルを作成、外部キー制約を含む"""
        logger.info("データベーステーブルの作成を開始...")
        
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 外部キー制約を有効化
                cursor.execute("PRAGMA foreign_keys = ON")
                
                # userテーブルを作成（他のテーブルが依存するため最初に作成）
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
                
                # hotelテーブルを作成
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
                
                # commentテーブルを作成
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
                
                # クエリパフォーマンス向上のためのインデックス作成
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_hotel_owner ON hotels (owner_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_comment_hotel ON comments (hotel_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_comment_user ON comments (user_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_username ON users (username)")
                
                conn.commit()
                logger.info("データベーステーブルの作成完了")
                
        except Exception as e:
            logger.error(f"データベーステーブル作成失敗: {e}")
            raise
    
    def insert_test_data(self):
        """テストデータの挿入（暗号化パスワードを使用）"""
        logger.info("テストデータの挿入を開始...")
        
        try:
            # テストユーザーを作成
            alice_salt, alice_hash = self.hash_password("secure123")
            bob_salt, bob_hash = self.hash_password("owner456")
            
            # ユーザーを挿入
            alice_id = self.db_manager.execute_insert(
                "INSERT INTO users (username, password_hash, password_salt, is_owner) VALUES (?, ?, ?, ?)",
                ('Alice', alice_hash, alice_salt, 0)
            )
            
            bob_id = self.db_manager.execute_insert(
                "INSERT INTO users (username, password_hash, password_salt, is_owner) VALUES (?, ?, ?, ?)",
                ('Bob', bob_hash, bob_salt, 1)
            )
            
            # ホテルを挿入
            hotel1_id = self.db_manager.execute_insert(
                "INSERT INTO hotels (hotel_name, address, latitude, longitude, owner_id, is_open) VALUES (?, ?, ?, ?, ?, ?)",
                ('〇〇銭湯', '東京都渋谷区1-1-1', 35.6581, 139.7017, bob_id, 1)
            )
            
            hotel2_id = self.db_manager.execute_insert(
                "INSERT INTO hotels (hotel_name, address, latitude, longitude, owner_id, is_open) VALUES (?, ?, ?, ?, ?, ?)",
                ('△△ホテル', '東京都新宿区2-2-2', 35.6895, 139.6917, bob_id, 0)
            )
            
            # コメントを挿入
            self.db_manager.execute_insert(
                "INSERT INTO comments (content, hotel_id, user_id, rating, is_positive) VALUES (?, ?, ?, ?, ?)",
                ('お湯が熱くて気持ちいい！とても良い体験でした。', hotel1_id, alice_id, 5, 1)
            )
            
            self.db_manager.execute_insert(
                "INSERT INTO comments (content, hotel_id, user_id, rating, is_positive) VALUES (?, ?, ?, ?, ?)",
                ('混んでいて入れなかった。残念です。', hotel2_id, alice_id, 2, 0)
            )
            
            logger.info("テストデータの挿入完了")
            
        except Exception as e:
            logger.error(f"テストデータ挿入失敗: {e}")
            raise
    
    def verify_database(self):
        """データベースが正しく作成されたかを検証"""
        logger.info("データベース構造を検証中...")
        
        try:
            # テーブルの存在確認
            tables = ['users', 'hotels', 'comments']
            for table in tables:
                if not self.db_manager.table_exists(table):
                    raise Exception(f"テーブル {table} が存在しません")
            
            # データが挿入されているか確認
            user_count = self.db_manager.execute_query("SELECT COUNT(*) as count FROM users")[0]['count']
            hotel_count = self.db_manager.execute_query("SELECT COUNT(*) as count FROM hotels")[0]['count']
            comment_count = self.db_manager.execute_query("SELECT COUNT(*) as count FROM comments")[0]['count']
            
            logger.info(f"データベース検証成功: {user_count} ユーザー, {hotel_count} ホテル, {comment_count} コメント")
            
        except Exception as e:
            logger.error(f"データベース検証失敗: {e}")
            raise

def main():
    """メイン関数"""
    try:
        creator = DatabaseCreator()
        
        # テーブル作成
        creator.create_tables()
        
        # テストデータ挿入
        creator.insert_test_data()
        
        # データベース検証
        creator.verify_database()
        
        print("✅ データベース作成・初期化完了！")
        
    except Exception as e:
        print(f"❌ データベース作成失敗: {e}")
        logger.error(f"データベース作成失敗: {e}")

if __name__ == "__main__":
    main()

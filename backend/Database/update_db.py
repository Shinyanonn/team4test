"""
データベース更新モジュール
改良版 - ユーザー認証、権限チェック、完全なCRUD操作を含む
"""
import hashlib
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from Database.database import DatabaseManager
from Database.config import SALT_LENGTH, HASH_ITERATIONS, MAX_COMMENT_LENGTH, MAX_HOTEL_NAME_LENGTH

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class UpdateService:
    """データ更新サービスクラス"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def _validate_id(self, id_value: Any, id_name: str) -> int:
        """IDパラメータを検証"""
        if not isinstance(id_value, int) or id_value <= 0:
            raise ValueError(f"{id_name} は正の整数である必要があります")
        return id_value
    
    def _validate_string(self, value: str, field_name: str, max_length: int, required: bool = True) -> str:
        """文字列パラメータを検証"""
        if required and (not value or not value.strip()):
            raise ValueError(f"{field_name} は空にできません")
        
        if value and len(value.strip()) > max_length:
            raise ValueError(f"{field_name} の長さは {max_length} 文字を超えることはできません")
        
        return value.strip() if value else ""
    
    def _verify_password(self, password: str, stored_hash: bytes, stored_salt: bytes) -> bool:
        """パスワードを検証"""
        hashed = hashlib.pbkdf2_hmac('sha256', 
                                   password.encode('utf-8'), 
                                   stored_salt, 
                                   HASH_ITERATIONS)
        return hashed == stored_hash
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """ユーザー認証"""
        try:
            if not username or not password:
                raise ValueError("ユーザー名とパスワードは空にできません")
            
            query = "SELECT user_id, username, password_hash, password_salt, is_owner FROM users WHERE username = ?"
            results = self.db_manager.execute_query(query, (username,))
            
            if not results:
                logger.warning(f"ユーザー認証失敗: ユーザー名 {username} が存在しません")
                return None
            
            user = results[0]
            
            if self._verify_password(password, user['password_hash'], user['password_salt']):
                logger.info(f"ユーザー {username} の認証成功")
                return {
                    'user_id': user['user_id'],
                    'username': user['username'],
                    'is_owner': bool(user['is_owner'])
                }
            else:
                logger.warning(f"ユーザー認証失敗: パスワード誤り (ユーザー名: {username})")
                return None
                
        except Exception as e:
            logger.error(f"ユーザー認証失敗: {e}")
            raise
    
    def _check_hotel_ownership(self, hotel_id: int, user_id: int) -> bool:
        """ユーザーがホテルを所有しているかチェック"""
        query = "SELECT owner_id FROM hotels WHERE hotel_id = ?"
        results = self.db_manager.execute_query(query, (hotel_id,))
        
        if not results:
            raise ValueError(f"ホテル {hotel_id} は存在しません")
        
        return results[0]['owner_id'] == user_id
    
    def update_hotel_status(self, hotel_id: int, is_open: bool, user_id: int) -> bool:
        """ホテル営業状態を更新（所有者のみ操作可能）"""
        try:
            self._validate_id(hotel_id, "ホテルID")
            self._validate_id(user_id, "ユーザーID")
            
            # ユーザーがホテル所有者かチェック
            if not self._check_hotel_ownership(hotel_id, user_id):
                raise PermissionError("ホテル所有者のみが営業状態を更新できます")
            
            status = 1 if is_open else 0
            query = "UPDATE hotels SET is_open = ?, updated_at = CURRENT_TIMESTAMP WHERE hotel_id = ?"
            rows_affected = self.db_manager.execute_update(query, (status, hotel_id))
            
            if rows_affected > 0:
                status_text = "営業" if is_open else "閉店"
                logger.info(f"ホテル {hotel_id} の状態を {status_text} に更新しました")
                return True
            else:
                logger.warning(f"ホテル状態更新失敗: ホテル {hotel_id} が存在しません")
                return False
                
        except Exception as e:
            logger.error(f"ホテル状態更新失敗 (ホテルID: {hotel_id}): {e}")
            raise
    
    def add_comment(self, content: str, hotel_id: int, user_id: int, rating: int, is_positive: bool = None) -> int:
        """コメントを追加"""
        try:
            # 入力を検証
            self._validate_string(content, "コメント内容", MAX_COMMENT_LENGTH)
            self._validate_id(hotel_id, "ホテルID")
            self._validate_id(user_id, "ユーザーID")
            
            if not isinstance(rating, int) or rating < 1 or rating > 5:
                raise ValueError("評価は1-5の整数である必要があります")
            
            # ポジティブ/ネガティブが明示されていない場合、評価に基づいて自動判定
            if is_positive is None:
                is_positive = rating >= 3
            
            # ホテルの存在確認
            hotel_query = "SELECT hotel_id FROM hotels WHERE hotel_id = ?"
            hotel_results = self.db_manager.execute_query(hotel_query, (hotel_id,))
            if not hotel_results:
                raise ValueError(f"ホテル {hotel_id} は存在しません")
            
            # ユーザーの存在確認
            user_query = "SELECT user_id FROM users WHERE user_id = ?"
            user_results = self.db_manager.execute_query(user_query, (user_id,))
            if not user_results:
                raise ValueError(f"ユーザー {user_id} は存在しません")
            
            # コメントを挿入
            insert_query = """
            INSERT INTO comments (content, hotel_id, user_id, rating, is_positive) 
            VALUES (?, ?, ?, ?, ?)
            """
            positive_value = 1 if is_positive else 0
            comment_id = self.db_manager.execute_insert(
                insert_query, 
                (content, hotel_id, user_id, rating, positive_value)
            )
            
            logger.info(f"コメント追加成功 (ID: {comment_id}, ホテル: {hotel_id}, ユーザー: {user_id})")
            return comment_id
            
        except Exception as e:
            logger.error(f"コメント追加失敗: {e}")
            raise
    
    def update_comment(self, comment_id: int, content: str, rating: int, user_id: int) -> bool:
        """コメントを更新（コメント作者のみ操作可能）"""
        try:
            self._validate_id(comment_id, "コメントID")
            self._validate_string(content, "コメント内容", MAX_COMMENT_LENGTH)
            self._validate_id(user_id, "ユーザーID")
            
            if not isinstance(rating, int) or rating < 1 or rating > 5:
                raise ValueError("評価は1-5の整数である必要があります")
            
            # コメントが存在し、そのユーザーのものかチェック
            check_query = "SELECT user_id FROM comments WHERE comment_id = ?"
            results = self.db_manager.execute_query(check_query, (comment_id,))
            
            if not results:
                raise ValueError(f"コメント {comment_id} は存在しません")
            
            if results[0]['user_id'] != user_id:
                raise PermissionError("自分のコメントのみ更新できます")
            
            # コメントを更新
            is_positive = 1 if rating >= 3 else 0
            update_query = """
            UPDATE comments 
            SET content = ?, rating = ?, is_positive = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE comment_id = ?
            """
            rows_affected = self.db_manager.execute_update(
                update_query, 
                (content, rating, is_positive, comment_id)
            )
            
            if rows_affected > 0:
                logger.info(f"コメント {comment_id} の更新成功")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"コメント更新失敗 (コメントID: {comment_id}): {e}")
            raise
    
    def delete_comment(self, comment_id: int, user_id: int, is_admin: bool = False) -> bool:
        """コメントを削除（コメント作者または管理者が操作可能）"""
        try:
            self._validate_id(comment_id, "コメントID")
            self._validate_id(user_id, "ユーザーID")
            
            # コメントの存在確認
            check_query = "SELECT user_id FROM comments WHERE comment_id = ?"
            results = self.db_manager.execute_query(check_query, (comment_id,))
            
            if not results:
                raise ValueError(f"コメント {comment_id} は存在しません")
            
            # 権限チェック
            if not is_admin and results[0]['user_id'] != user_id:
                raise PermissionError("自分のコメントのみ削除できます")
            
            # コメントを削除
            delete_query = "DELETE FROM comments WHERE comment_id = ?"
            rows_affected = self.db_manager.execute_update(delete_query, (comment_id,))
            
            if rows_affected > 0:
                logger.info(f"コメント {comment_id} の削除成功")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"コメント削除失敗 (コメントID: {comment_id}): {e}")
            raise
    
    def add_hotel(self, hotel_name: str, address: str, latitude: float, longitude: float, owner_id: int) -> int:
        """新しいホテルを追加（ホテル所有者のみ操作可能）"""
        try:
            # 入力を検証
            self._validate_string(hotel_name, "ホテル名", MAX_HOTEL_NAME_LENGTH)
            self._validate_id(owner_id, "所有者ID")
            
            if address:
                self._validate_string(address, "住所", 200, required=False)
            
            if latitude is not None and (latitude < -90 or latitude > 90):
                raise ValueError("緯度は-90から90の間である必要があります")
            
            if longitude is not None and (longitude < -180 or longitude > 180):
                raise ValueError("経度は-180から180の間である必要があります")
            
            # ユーザーがホテル所有者かチェック
            user_query = "SELECT is_owner FROM users WHERE user_id = ?"
            user_results = self.db_manager.execute_query(user_query, (owner_id,))
            
            if not user_results:
                raise ValueError(f"ユーザー {owner_id} は存在しません")
            
            if not user_results[0]['is_owner']:
                raise PermissionError("ホテル所有者のみがホテルを追加できます")
            
            # ホテルを挿入
            insert_query = """
            INSERT INTO hotels (hotel_name, address, latitude, longitude, owner_id) 
            VALUES (?, ?, ?, ?, ?)
            """
            hotel_id = self.db_manager.execute_insert(
                insert_query, 
                (hotel_name, address, latitude, longitude, owner_id)
            )
            
            logger.info(f"ホテル追加成功 (ID: {hotel_id}, 名前: {hotel_name})")
            return hotel_id
            
        except Exception as e:
            logger.error(f"ホテル追加失敗: {e}")
            raise

def main():
    """更新機能のデモンストレーション"""
    try:
        update_service = UpdateService()
        
        # ユーザー認証例
        print("=== ユーザー認証テスト ===")
        user = update_service.authenticate_user("Alice", "secure123")
        if user:
            print(f"ユーザー認証成功: {user['username']}")
            
            # コメント追加例
            print("\n=== コメント追加 ===")
            comment_id = update_service.add_comment(
                "サービスが良く、環境も快適、おすすめ！", 
                1,  # hotel_id
                user['user_id'], 
                5,  # rating
                True  # is_positive
            )
            print(f"コメント追加成功、ID: {comment_id}")
            
        # ホテル所有者認証例
        owner = update_service.authenticate_user("Bob", "owner456")
        if owner and owner['is_owner']:
            print(f"\n=== ホテル所有者認証成功: {owner['username']} ===")
            
            # ホテル状態更新例
            print("ホテル状態を更新中...")
            success = update_service.update_hotel_status(1, True, owner['user_id'])
            if success:
                print("ホテル状態更新成功")
        
    except Exception as e:
        print(f"更新デモンストレーション失敗: {e}")

if __name__ == "__main__":
    main()

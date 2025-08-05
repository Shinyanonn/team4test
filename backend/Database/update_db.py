"""
数据库更新模块
改进版本 - 包含用户认证、权限检查和完整的CRUD操作
"""
import hashlib
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from Database.database import DatabaseManager
from Database.config import SALT_LENGTH, HASH_ITERATIONS, MAX_COMMENT_LENGTH, MAX_HOTEL_NAME_LENGTH

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class UpdateService:
    """数据更新服务类"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def _validate_id(self, id_value: Any, id_name: str) -> int:
        """验证ID参数"""
        if not isinstance(id_value, int) or id_value <= 0:
            raise ValueError(f"{id_name} 必须是正整数")
        return id_value
    
    def _validate_string(self, value: str, field_name: str, max_length: int, required: bool = True) -> str:
        """验证字符串参数"""
        if required and (not value or not value.strip()):
            raise ValueError(f"{field_name} 不能为空")
        
        if value and len(value.strip()) > max_length:
            raise ValueError(f"{field_name} 长度不能超过 {max_length} 个字符")
        
        return value.strip() if value else ""
    
    def _verify_password(self, password: str, stored_hash: bytes, stored_salt: bytes) -> bool:
        """验证密码"""
        hashed = hashlib.pbkdf2_hmac('sha256', 
                                   password.encode('utf-8'), 
                                   stored_salt, 
                                   HASH_ITERATIONS)
        return hashed == stored_hash
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """用户认证"""
        try:
            if not username or not password:
                raise ValueError("用户名和密码不能为空")
            
            query = "SELECT user_id, username, password_hash, password_salt, is_owner FROM users WHERE username = ?"
            results = self.db_manager.execute_query(query, (username,))
            
            if not results:
                logger.warning(f"用户认证失败: 用户名 {username} 不存在")
                return None
            
            user = results[0]
            
            if self._verify_password(password, user['password_hash'], user['password_salt']):
                logger.info(f"用户 {username} 认证成功")
                return {
                    'user_id': user['user_id'],
                    'username': user['username'],
                    'is_owner': bool(user['is_owner'])
                }
            else:
                logger.warning(f"用户认证失败: 密码错误 (用户名: {username})")
                return None
                
        except Exception as e:
            logger.error(f"用户认证失败: {e}")
            raise
    
    def _check_hotel_ownership(self, hotel_id: int, user_id: int) -> bool:
        """检查用户是否拥有酒店"""
        query = "SELECT owner_id FROM hotels WHERE hotel_id = ?"
        results = self.db_manager.execute_query(query, (hotel_id,))
        
        if not results:
            raise ValueError(f"酒店 {hotel_id} 不存在")
        
        return results[0]['owner_id'] == user_id
    
    def update_hotel_status(self, hotel_id: int, is_open: bool, user_id: int) -> bool:
        """更新酒店营业状态（仅所有者可操作）"""
        try:
            self._validate_id(hotel_id, "酒店ID")
            self._validate_id(user_id, "用户ID")
            
            # 检查用户是否是酒店所有者
            if not self._check_hotel_ownership(hotel_id, user_id):
                raise PermissionError("只有酒店所有者可以更新营业状态")
            
            status = 1 if is_open else 0
            query = "UPDATE hotels SET is_open = ?, updated_at = CURRENT_TIMESTAMP WHERE hotel_id = ?"
            rows_affected = self.db_manager.execute_update(query, (status, hotel_id))
            
            if rows_affected > 0:
                status_text = "营业" if is_open else "关闭"
                logger.info(f"酒店 {hotel_id} 状态已更新为: {status_text}")
                return True
            else:
                logger.warning(f"更新酒店状态失败: 酒店 {hotel_id} 不存在")
                return False
                
        except Exception as e:
            logger.error(f"更新酒店状态失败 (酒店ID: {hotel_id}): {e}")
            raise
    
    def add_comment(self, content: str, hotel_id: int, user_id: int, rating: int, is_positive: bool = None) -> int:
        """添加评论"""
        try:
            # 验证输入
            self._validate_string(content, "评论内容", MAX_COMMENT_LENGTH)
            self._validate_id(hotel_id, "酒店ID")
            self._validate_id(user_id, "用户ID")
            
            if not isinstance(rating, int) or rating < 1 or rating > 5:
                raise ValueError("评分必须是1-5之间的整数")
            
            # 如果没有明确指定正负面，根据评分自动判断
            if is_positive is None:
                is_positive = rating >= 3
            
            # 检查酒店是否存在
            hotel_query = "SELECT hotel_id FROM hotels WHERE hotel_id = ?"
            hotel_results = self.db_manager.execute_query(hotel_query, (hotel_id,))
            if not hotel_results:
                raise ValueError(f"酒店 {hotel_id} 不存在")
            
            # 检查用户是否存在
            user_query = "SELECT user_id FROM users WHERE user_id = ?"
            user_results = self.db_manager.execute_query(user_query, (user_id,))
            if not user_results:
                raise ValueError(f"用户 {user_id} 不存在")
            
            # 插入评论
            insert_query = """
            INSERT INTO comments (content, hotel_id, user_id, rating, is_positive) 
            VALUES (?, ?, ?, ?, ?)
            """
            positive_value = 1 if is_positive else 0
            comment_id = self.db_manager.execute_insert(
                insert_query, 
                (content, hotel_id, user_id, rating, positive_value)
            )
            
            logger.info(f"评论添加成功 (ID: {comment_id}, 酒店: {hotel_id}, 用户: {user_id})")
            return comment_id
            
        except Exception as e:
            logger.error(f"添加评论失败: {e}")
            raise
    
    def update_comment(self, comment_id: int, content: str, rating: int, user_id: int) -> bool:
        """更新评论（仅评论作者可操作）"""
        try:
            self._validate_id(comment_id, "评论ID")
            self._validate_string(content, "评论内容", MAX_COMMENT_LENGTH)
            self._validate_id(user_id, "用户ID")
            
            if not isinstance(rating, int) or rating < 1 or rating > 5:
                raise ValueError("评分必须是1-5之间的整数")
            
            # 检查评论是否存在且属于该用户
            check_query = "SELECT user_id FROM comments WHERE comment_id = ?"
            results = self.db_manager.execute_query(check_query, (comment_id,))
            
            if not results:
                raise ValueError(f"评论 {comment_id} 不存在")
            
            if results[0]['user_id'] != user_id:
                raise PermissionError("只能更新自己的评论")
            
            # 更新评论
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
                logger.info(f"评论 {comment_id} 更新成功")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"更新评论失败 (评论ID: {comment_id}): {e}")
            raise
    
    def delete_comment(self, comment_id: int, user_id: int, is_admin: bool = False) -> bool:
        """删除评论（评论作者或管理员可操作）"""
        try:
            self._validate_id(comment_id, "评论ID")
            self._validate_id(user_id, "用户ID")
            
            # 检查评论是否存在
            check_query = "SELECT user_id FROM comments WHERE comment_id = ?"
            results = self.db_manager.execute_query(check_query, (comment_id,))
            
            if not results:
                raise ValueError(f"评论 {comment_id} 不存在")
            
            # 检查权限
            if not is_admin and results[0]['user_id'] != user_id:
                raise PermissionError("只能删除自己的评论")
            
            # 删除评论
            delete_query = "DELETE FROM comments WHERE comment_id = ?"
            rows_affected = self.db_manager.execute_update(delete_query, (comment_id,))
            
            if rows_affected > 0:
                logger.info(f"评论 {comment_id} 删除成功")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"删除评论失败 (评论ID: {comment_id}): {e}")
            raise
    
    def add_hotel(self, hotel_name: str, address: str, latitude: float, longitude: float, owner_id: int) -> int:
        """添加新酒店（仅酒店所有者可操作）"""
        try:
            # 验证输入
            self._validate_string(hotel_name, "酒店名称", MAX_HOTEL_NAME_LENGTH)
            self._validate_id(owner_id, "所有者ID")
            
            if address:
                self._validate_string(address, "地址", 200, required=False)
            
            if latitude is not None and (latitude < -90 or latitude > 90):
                raise ValueError("纬度必须在-90到90之间")
            
            if longitude is not None and (longitude < -180 or longitude > 180):
                raise ValueError("经度必须在-180到180之间")
            
            # 检查用户是否是酒店所有者
            user_query = "SELECT is_owner FROM users WHERE user_id = ?"
            user_results = self.db_manager.execute_query(user_query, (owner_id,))
            
            if not user_results:
                raise ValueError(f"用户 {owner_id} 不存在")
            
            if not user_results[0]['is_owner']:
                raise PermissionError("只有酒店所有者可以添加酒店")
            
            # 插入酒店
            insert_query = """
            INSERT INTO hotels (hotel_name, address, latitude, longitude, owner_id) 
            VALUES (?, ?, ?, ?, ?)
            """
            hotel_id = self.db_manager.execute_insert(
                insert_query, 
                (hotel_name, address, latitude, longitude, owner_id)
            )
            
            logger.info(f"酒店添加成功 (ID: {hotel_id}, 名称: {hotel_name})")
            return hotel_id
            
        except Exception as e:
            logger.error(f"添加酒店失败: {e}")
            raise

def main():
    """演示更新功能"""
    try:
        update_service = UpdateService()
        
        # 用户认证示例
        print("=== 用户认证测试 ===")
        user = update_service.authenticate_user("Alice", "secure123")
        if user:
            print(f"用户认证成功: {user['username']}")
            
            # 添加评论示例
            print("\n=== 添加评论 ===")
            comment_id = update_service.add_comment(
                "服务很好，环境舒适，推荐！", 
                1,  # hotel_id
                user['user_id'], 
                5,  # rating
                True  # is_positive
            )
            print(f"评论添加成功，ID: {comment_id}")
            
        # 酒店所有者认证示例
        owner = update_service.authenticate_user("Bob", "owner456")
        if owner and owner['is_owner']:
            print(f"\n=== 酒店所有者认证成功: {owner['username']} ===")
            
            # 更新酒店状态示例
            print("更新酒店状态...")
            success = update_service.update_hotel_status(1, True, owner['user_id'])
            if success:
                print("酒店状态更新成功")
        
    except Exception as e:
        print(f"更新演示失败: {e}")

if __name__ == "__main__":
    main()

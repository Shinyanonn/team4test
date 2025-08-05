"""
数据库查询模块
改进版本 - 包含输入验证、错误处理和更丰富的查询功能
"""
import logging
from typing import List, Dict, Optional, Any
from Database.database import DatabaseManager
from Database.config import MAX_USERNAME_LENGTH

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class QueryService:
    """数据查询服务类"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def _validate_id(self, id_value: Any, id_name: str) -> int:
        """验证ID参数"""
        if not isinstance(id_value, int) or id_value <= 0:
            raise ValueError(f"{id_name} 必须是正整数")
        return id_value
    
    def get_all_hotels(self, include_closed: bool = False) -> List[Dict]:
        """获取所有酒店信息"""
        try:
            if include_closed:
                query = """
                SELECT h.*, u.username as owner_name 
                FROM hotels h 
                LEFT JOIN users u ON h.owner_id = u.user_id 
                ORDER BY h.hotel_name
                """
            else:
                query = """
                SELECT h.*, u.username as owner_name 
                FROM hotels h 
                LEFT JOIN users u ON h.owner_id = u.user_id 
                WHERE h.is_open = 1 
                ORDER BY h.hotel_name
                """
            
            results = self.db_manager.execute_query(query)
            hotels = []
            
            for row in results:
                hotel = {
                    'hotel_id': row['hotel_id'],
                    'hotel_name': row['hotel_name'],
                    'address': row['address'],
                    'latitude': row['latitude'],
                    'longitude': row['longitude'],
                    'owner_name': row['owner_name'],
                    'is_open': bool(row['is_open']),
                    'created_at': row['created_at'],
                    'updated_at': row['updated_at']
                }
                hotels.append(hotel)
            
            logger.info(f"获取到 {len(hotels)} 个酒店")
            return hotels
            
        except Exception as e:
            logger.error(f"获取酒店列表失败: {e}")
            raise
    
    def get_hotel_by_id(self, hotel_id: int) -> Optional[Dict]:
        """根据ID获取单个酒店信息"""
        try:
            self._validate_id(hotel_id, "酒店ID")
            
            query = """
            SELECT h.*, u.username as owner_name 
            FROM hotels h 
            LEFT JOIN users u ON h.owner_id = u.user_id 
            WHERE h.hotel_id = ?
            """
            
            results = self.db_manager.execute_query(query, (hotel_id,))
            
            if not results:
                return None
            
            row = results[0]
            hotel = {
                'hotel_id': row['hotel_id'],
                'hotel_name': row['hotel_name'],
                'address': row['address'],
                'latitude': row['latitude'],
                'longitude': row['longitude'],
                'owner_name': row['owner_name'],
                'is_open': bool(row['is_open']),
                'created_at': row['created_at'],
                'updated_at': row['updated_at']
            }
            
            return hotel
            
        except Exception as e:
            logger.error(f"获取酒店信息失败 (ID: {hotel_id}): {e}")
            raise
    
    def get_comments_by_hotel(self, hotel_id: int, include_user_info: bool = True) -> List[Dict]:
        """获取指定酒店的所有评论"""
        try:
            self._validate_id(hotel_id, "酒店ID")
            
            if include_user_info:
                query = """
                SELECT c.*, u.username 
                FROM comments c 
                JOIN users u ON c.user_id = u.user_id 
                WHERE c.hotel_id = ? 
                ORDER BY c.created_at DESC
                """
            else:
                query = """
                SELECT * FROM comments 
                WHERE hotel_id = ? 
                ORDER BY created_at DESC
                """
            
            results = self.db_manager.execute_query(query, (hotel_id,))
            comments = []
            
            for row in results:
                comment = {
                    'comment_id': row['comment_id'],
                    'content': row['content'],
                    'hotel_id': row['hotel_id'],
                    'user_id': row['user_id'],
                    'rating': row['rating'],
                    'is_positive': bool(row['is_positive']),
                    'created_at': row['created_at']
                }
                
                if include_user_info:
                    comment['username'] = row['username']
                
                comments.append(comment)
            
            logger.info(f"获取到酒店 {hotel_id} 的 {len(comments)} 条评论")
            return comments
            
        except Exception as e:
            logger.error(f"获取酒店评论失败 (酒店ID: {hotel_id}): {e}")
            raise
    
    def get_user_comments(self, user_id: int) -> List[Dict]:
        """获取指定用户的所有评论"""
        try:
            self._validate_id(user_id, "用户ID")
            
            query = """
            SELECT c.*, h.hotel_name 
            FROM comments c 
            JOIN hotels h ON c.hotel_id = h.hotel_id 
            WHERE c.user_id = ? 
            ORDER BY c.created_at DESC
            """
            
            results = self.db_manager.execute_query(query, (user_id,))
            comments = []
            
            for row in results:
                comment = {
                    'comment_id': row['comment_id'],
                    'content': row['content'],
                    'hotel_id': row['hotel_id'],
                    'hotel_name': row['hotel_name'],
                    'rating': row['rating'],
                    'is_positive': bool(row['is_positive']),
                    'created_at': row['created_at']
                }
                comments.append(comment)
            
            logger.info(f"获取到用户 {user_id} 的 {len(comments)} 条评论")
            return comments
            
        except Exception as e:
            logger.error(f"获取用户评论失败 (用户ID: {user_id}): {e}")
            raise
    
    def search_hotels_by_name(self, keyword: str) -> List[Dict]:
        """根据名称搜索酒店"""
        try:
            if not keyword or len(keyword.strip()) < 2:
                raise ValueError("搜索关键词至少需要2个字符")
            
            keyword = f"%{keyword.strip()}%"
            query = """
            SELECT h.*, u.username as owner_name 
            FROM hotels h 
            LEFT JOIN users u ON h.owner_id = u.user_id 
            WHERE h.hotel_name LIKE ? AND h.is_open = 1 
            ORDER BY h.hotel_name
            """
            
            results = self.db_manager.execute_query(query, (keyword,))
            hotels = []
            
            for row in results:
                hotel = {
                    'hotel_id': row['hotel_id'],
                    'hotel_name': row['hotel_name'],
                    'address': row['address'],
                    'latitude': row['latitude'],
                    'longitude': row['longitude'],
                    'owner_name': row['owner_name'],
                    'is_open': bool(row['is_open']),
                    'created_at': row['created_at']
                }
                hotels.append(hotel)
            
            logger.info(f"搜索到 {len(hotels)} 个匹配的酒店")
            return hotels
            
        except Exception as e:
            logger.error(f"搜索酒店失败 (关键词: {keyword}): {e}")
            raise
    
    def get_hotel_statistics(self, hotel_id: int) -> Dict:
        """获取酒店统计信息"""
        try:
            self._validate_id(hotel_id, "酒店ID")
            
            # 检查酒店是否存在
            hotel = self.get_hotel_by_id(hotel_id)
            if not hotel:
                raise ValueError(f"酒店 {hotel_id} 不存在")
            
            # 获取评论统计
            stats_query = """
            SELECT 
                COUNT(*) as total_comments,
                AVG(rating) as avg_rating,
                SUM(CASE WHEN is_positive = 1 THEN 1 ELSE 0 END) as positive_comments,
                SUM(CASE WHEN is_positive = 0 THEN 1 ELSE 0 END) as negative_comments
            FROM comments 
            WHERE hotel_id = ?
            """
            
            results = self.db_manager.execute_query(stats_query, (hotel_id,))
            stats = results[0]
            
            statistics = {
                'hotel_id': hotel_id,
                'hotel_name': hotel['hotel_name'],
                'total_comments': stats['total_comments'] or 0,
                'average_rating': round(stats['avg_rating'], 2) if stats['avg_rating'] else 0,
                'positive_comments': stats['positive_comments'] or 0,
                'negative_comments': stats['negative_comments'] or 0
            }
            
            # 计算正面评价比例
            total = statistics['total_comments']
            if total > 0:
                statistics['positive_ratio'] = round((statistics['positive_comments'] / total) * 100, 1)
            else:
                statistics['positive_ratio'] = 0
            
            return statistics
            
        except Exception as e:
            logger.error(f"获取酒店统计失败 (酒店ID: {hotel_id}): {e}")
            raise

def main():
    """演示查询功能"""
    try:
        query_service = QueryService()
        
        print("=== 所有开放的酒店 ===")
        hotels = query_service.get_all_hotels()
        for hotel in hotels:
            print(f"酒店: {hotel['hotel_name']}, 地址: {hotel['address']}, 状态: {'营业' if hotel['is_open'] else '关闭'}")
        
        if hotels:
            hotel_id = hotels[0]['hotel_id']
            print(f"\n=== 酒店 {hotel_id} 的评论 ===")
            comments = query_service.get_comments_by_hotel(hotel_id)
            for comment in comments:
                print(f"用户: {comment['username']}, 评分: {comment['rating']}, 内容: {comment['content']}")
            
            print(f"\n=== 酒店 {hotel_id} 的统计信息 ===")
            stats = query_service.get_hotel_statistics(hotel_id)
            print(f"总评论数: {stats['total_comments']}")
            print(f"平均评分: {stats['average_rating']}")
            print(f"正面评价率: {stats['positive_ratio']}%")
        
    except Exception as e:
        print(f"查询演示失败: {e}")

if __name__ == "__main__":
    main()

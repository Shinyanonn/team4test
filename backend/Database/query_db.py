"""
データベースクエリモジュール
改良版 - 入力検証、エラーハンドリング、より豊富なクエリ機能を含む
"""
import logging
from typing import List, Dict, Optional, Any
from Database.database import DatabaseManager
from Database.config import MAX_USERNAME_LENGTH

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class QueryService:
    """データクエリサービスクラス"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def _validate_id(self, id_value: Any, id_name: str) -> int:
        """IDパラメータを検証"""
        if not isinstance(id_value, int) or id_value <= 0:
            raise ValueError(f"{id_name} は正の整数である必要があります")
        return id_value
    
    def get_all_hotels(self, include_closed: bool = False) -> List[Dict]:
        """全てのホテル情報を取得"""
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
            
            logger.info(f"{len(hotels)} 件のホテルを取得しました")
            return hotels
            
        except Exception as e:
            logger.error(f"ホテル一覧取得失敗: {e}")
            raise
    
    def get_hotel_by_id(self, hotel_id: int) -> Optional[Dict]:
        """IDに基づいて単一のホテル情報を取得"""
        try:
            self._validate_id(hotel_id, "ホテルID")
            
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
            logger.error(f"ホテル情報取得失敗 (ID: {hotel_id}): {e}")
            raise
    
    def get_comments_by_hotel(self, hotel_id: int, include_user_info: bool = True) -> List[Dict]:
        """指定されたホテルの全てのコメントを取得"""
        try:
            self._validate_id(hotel_id, "ホテルID")
            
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
            
            logger.info(f"ホテル {hotel_id} の {len(comments)} 件のコメントを取得しました")
            return comments
            
        except Exception as e:
            logger.error(f"ホテルコメント取得失敗 (ホテルID: {hotel_id}): {e}")
            raise
    
    def get_user_comments(self, user_id: int) -> List[Dict]:
        """指定されたユーザーの全てのコメントを取得"""
        try:
            self._validate_id(user_id, "ユーザーID")
            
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
            
            logger.info(f"ユーザー {user_id} の {len(comments)} 件のコメントを取得しました")
            return comments
            
        except Exception as e:
            logger.error(f"ユーザーコメント取得失敗 (ユーザーID: {user_id}): {e}")
            raise
    
    def search_hotels_by_name(self, keyword: str) -> List[Dict]:
        """名前でホテルを検索"""
        try:
            if not keyword or len(keyword.strip()) < 2:
                raise ValueError("検索キーワードは少なくとも2文字必要です")
            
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
            
            logger.info(f"{len(hotels)} 件のマッチするホテルを検索しました")
            return hotels
            
        except Exception as e:
            logger.error(f"ホテル検索失敗 (キーワード: {keyword}): {e}")
            raise
    
    def get_hotel_statistics(self, hotel_id: int) -> Dict:
        """ホテル統計情報を取得"""
        try:
            self._validate_id(hotel_id, "ホテルID")
            
            # ホテルの存在確認
            hotel = self.get_hotel_by_id(hotel_id)
            if not hotel:
                raise ValueError(f"ホテル {hotel_id} は存在しません")
            
            # コメント統計を取得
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
            
            # ポジティブ評価比率を計算
            total = statistics['total_comments']
            if total > 0:
                statistics['positive_ratio'] = round((statistics['positive_comments'] / total) * 100, 1)
            else:
                statistics['positive_ratio'] = 0
            
            return statistics
            
        except Exception as e:
            logger.error(f"ホテル統計取得失敗 (ホテルID: {hotel_id}): {e}")
            raise

def main():
    """クエリ機能のデモンストレーション"""
    try:
        query_service = QueryService()
        
        print("=== 営業中の全ホテル ===")
        hotels = query_service.get_all_hotels()
        for hotel in hotels:
            print(f"ホテル: {hotel['hotel_name']}, 住所: {hotel['address']}, 状態: {'営業中' if hotel['is_open'] else '閉店'}")
        
        if hotels:
            hotel_id = hotels[0]['hotel_id']
            print(f"\n=== ホテル {hotel_id} のコメント ===")
            comments = query_service.get_comments_by_hotel(hotel_id)
            for comment in comments:
                print(f"ユーザー: {comment['username']}, 評価: {comment['rating']}, 内容: {comment['content']}")
            
            print(f"\n=== ホテル {hotel_id} の統計情報 ===")
            stats = query_service.get_hotel_statistics(hotel_id)
            print(f"総コメント数: {stats['total_comments']}")
            print(f"平均評価: {stats['average_rating']}")
            print(f"ポジティブ評価率: {stats['positive_ratio']}%")
        
    except Exception as e:
        print(f"クエリデモンストレーション失敗: {e}")

if __name__ == "__main__":
    main()

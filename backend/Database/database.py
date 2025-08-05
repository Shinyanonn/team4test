"""
データベース基底クラス、接続管理と汎用操作を処理
"""
import sqlite3
import logging
from contextlib import contextmanager
from typing import List, Tuple, Any, Optional
from Database.config import DATABASE_PATH

class DatabaseManager:
    """データベースマネージャークラス"""
    
    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
    
    @contextmanager
    def get_connection(self):
        """データベース接続のコンテキストマネージャーを取得"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # 辞書式アクセスを有効化
            yield conn
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            self.logger.error(f"データベース操作エラー: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def execute_query(self, query: str, params: Tuple = ()) -> List[sqlite3.Row]:
        """クエリを実行して結果を返す"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                return cursor.fetchall()
        except sqlite3.Error as e:
            self.logger.error(f"クエリ失敗: {query}, パラメータ: {params}, エラー: {e}")
            raise
    
    def execute_update(self, query: str, params: Tuple = ()) -> int:
        """更新操作を実行して影響を受けた行数を返す"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                return cursor.rowcount
        except sqlite3.Error as e:
            self.logger.error(f"更新失敗: {query}, パラメータ: {params}, エラー: {e}")
            raise
    
    def execute_insert(self, query: str, params: Tuple = ()) -> int:
        """挿入操作を実行して新しく挿入されたレコードのIDを返す"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                return cursor.lastrowid
        except sqlite3.Error as e:
            self.logger.error(f"挿入失敗: {query}, パラメータ: {params}, エラー: {e}")
            raise
    
    def table_exists(self, table_name: str) -> bool:
        """テーブルが存在するかチェック"""
        query = "SELECT name FROM sqlite_master WHERE type='table' AND name=?"
        result = self.execute_query(query, (table_name,))
        return len(result) > 0
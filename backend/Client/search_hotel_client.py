# clients/search_hotel_client.py
import os
import requests
from typing import List, Dict, Optional

class SearchHotelClient:
    """
    楽天トラベル Keyword Hotel Search API 呼び出しをカプセル化し、フォーマットされたホテルリストを返す。
    ドメインとパスを動的に結合し、後続のメンテナンスを容易にする。
    """
    API_DOMAIN = "https://app.rakuten.co.jp"
    SEARCH_PATH = "https:/services/api/Travel/SimpleHotelSearch/20170426?format=json&applicationId=e06e2a5afcf14b52139c1fb6c58e9dbc"

    def __init__(self, app_id: Optional[str] = None):
        """
        :param app_id: 楽天 API の applicationId、オプション；渡されない場合は環境変数 RAKUTEN_APP_ID から読み取る。
        """
        self.app_id = app_id or os.getenv("RAKUTEN_APP_ID")
        if not self.app_id:
            raise ValueError("RAKUTEN_APP_ID 環境変数を提供するか、app_id を明示的に渡す必要があります")

    def _request(self, path: str, params: Dict[str, any]) -> Dict:
        """
        楽天 Travel API を呼び出すための汎用 HTTP GET リクエストメソッド。
        :param path: API パス、例：SEARCH_PATH
        :param params: パラメータ辞書、applicationId と format は含まない
        :return: 解析された JSON レスポンス
        """
        url = f"{self.API_DOMAIN}{path}"
        # 共通パラメータを注入
        params.update({
            "applicationId": self.app_id,
            "format": "json",
        })
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    def search_hotels(
        self,
        keyword: str,
        page: int = 1,
        hits: int = 10,
        **kwargs
    ) -> List[Dict]:
        """
        キーワードでホテルを検索する。

        :param keyword: 都市名、駅名、またはホテル名
        :param page: ページ番号（>=1）
        :param hits: 1ページあたりの件数（1-30）
        :param kwargs: 追加のオプションパラメータ、例：latitude, longitude, checkinDate, checkoutDate など
        :return: ホテル情報リスト、各項目には番号、名前、住所、評価、最低価格、画像リンク、詳細ページリンクなどのフィールドが含まれる
        """
        # 汎用リクエストを呼び出し
        data = self._request(
            self.SEARCH_PATH,
            {"keyword": keyword, "page": page, "hits": hits, **kwargs}
        )
        hotels: List[Dict] = []
        for entry in data.get("hotels", []):
            info = entry.get("hotel", [])[0].get("hotelBasicInfo", {})
            hotels.append({
                "hotelNo": info.get("hotelNo"),
                "name": info.get("hotelName"),
                "address": info.get("address1", "") + info.get("address2", ""),
                "reviewAverage": info.get("reviewAverage"),
                "lowestPrice": info.get("hotelMinCharge"),
                "imageUrl": info.get("hotelImageUrl"),
                "detailUrl": info.get("hotelInformationUrl"),
            })
        return hotels

# routers/search_hotel_router.py
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List, Dict
from clients.search_hotel_client import SearchHotelClient

router = APIRouter()
client = SearchHotelClient()

@router.get(
    "/",
    response_model=List[Dict],
    summary="Search hotels by keyword"
)
def search_hotels(
    keyword: str = Query(..., description="City name, station name, or hotel name to search"),
    page: int = Query(1, ge=1, description="Page number (>=1)"),
    hits: int = Query(10, ge=1, le=30, description="Number of results per page (1-30)"),
    checkinDate: Optional[str] = Query(
        None,
        regex=r"^\d{4}-\d{2}-\d{2}$",
        description="Check-in date in YYYY-MM-DD format"
    ),
    checkoutDate: Optional[str] = Query(
        None,
        regex=r"^\d{4}-\d{2}-\d{2}$",
        description="Check-out date in YYYY-MM-DD format"
    )
) -> List[Dict]:
    """
    Endpoint to search hotels via Rakuten Travel API.
    Returns a list of hotels with basic info.
    """
    try:
        params: Dict[str, any] = {"page": page, "hits": hits}
        if checkinDate:
            params["checkinDate"] = checkinDate
        if checkoutDate:
            params["checkoutDate"] = checkoutDate
        # Call the client with keyword and optional params
        return client.search_hotels(keyword=keyword, **params)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

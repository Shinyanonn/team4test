from fastapi import FastAPI
from routers.search_hotel_router import router as search_hotel_router

app = FastAPI(title="Hotel Search Service")
app.include_router(search_hotel_router, prefix="/search_hotel", tags=["SearchHotel"])

# app.include_router(comment_router, prefix="/comment", tags=["Comment"])
# app.include_router(user_router,    prefix="/user",    tags=["User"])
# 上記はWangのコードであり、参考として使用できる。

from fastapi import FastAPI
from routers.search_hotel_router import router as search_hotel_router

app = FastAPI(title="Hotel Search Service")
app.include_router(search_hotel_router, prefix="/search_hotel", tags=["SearchHotel"])

# app.include_router(comment_router, prefix="/comment", tags=["Comment"])
# app.include_router(user_router,    prefix="/user",    tags=["User"])
# 上記はWangのコードであり、参考として使用できる。

import os
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict

# データベースサービスと設定をインポート
from Database.query_db import QueryService
from Database.update_db import UpdateService
from Database.create_db import DatabaseCreator
from Database.config import DATABASE_PATH

# FastAPIアプリケーションのインスタンスを作成
app = FastAPI()

# CORS (Cross-Origin Resource Sharing) の設定
# フロントエンドからのリクエストを許可するために必要
origins = [
    "http://localhost:3000",  # Reactのデフォルト開発サーバー
    "http://localhost:5173",  # Viteのデフォルト開発サーバー
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# データベースサービスのインスタンスを作成
query_service = QueryService()
update_service = UpdateService()

# --- Pydanticモデル定義 ---
# APIのデータの型を定義し、バリデーションを行う

class Hotel(BaseModel):
    hotel_id: int
    hotel_name: str
    address: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    owner_name: Optional[str]
    is_open: bool
    created_at: str
    updated_at: Optional[str]

class Comment(BaseModel):
    comment_id: int
    content: str
    hotel_id: int
    user_id: int
    rating: int
    is_positive: bool
    created_at: str
    username: Optional[str] = None

class CommentCreate(BaseModel):
    content: str
    hotel_id: int
    user_id: int # 本来は認証トークンから取得するべき
    rating: int

class UserLogin(BaseModel):
    username: str
    password: str

class User(BaseModel):
    user_id: int
    username: str
    is_owner: bool

class HotelStatistics(BaseModel):
    hotel_id: int
    hotel_name: str
    total_comments: int
    average_rating: float
    positive_comments: int
    negative_comments: int
    positive_ratio: float

# --- アプリケーション起動時のイベント ---

@app.on_event("startup")
def on_startup():
    """アプリケーション起動時にデータベースを初期化する"""
    # データベースファイルが存在しない場合のみ作成・初期化
    if not os.path.exists(DATABASE_PATH):
        print("データベースファイルが見つかりません。初期化を開始します...")
        creator = DatabaseCreator()
        creator.create_tables()
        creator.insert_test_data()
        creator.verify_database()
        print("データベースの初期化が完了しました。")
    else:
        print("データベースは既に存在します。")

# --- APIエンドポイント定義 ---

@app.get("/")
def read_root():
    return {"message": "銭湯・ホテルレビューアプリへようこそ！"}

@app.post("/login", response_model=User)
def login(user_credentials: UserLogin):
    """ユーザー認証"""
    user = update_service.authenticate_user(user_credentials.username, user_credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ユーザー名またはパスワードが正しくありません",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

@app.get("/hotels", response_model=List[Hotel])
def get_hotels(include_closed: bool = False):
    """全てのホテル情報を取得する"""
    try:
        return query_service.get_all_hotels(include_closed)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/hotels/{hotel_id}", response_model=Hotel)
def get_hotel(hotel_id: int):
    """指定されたIDのホテル情報を取得する"""
    try:
        hotel = query_service.get_hotel_by_id(hotel_id)
        if hotel is None:
            raise HTTPException(status_code=404, detail="ホテルが見つかりません")
        return hotel
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/hotels/{hotel_id}/comments", response_model=List[Comment])
def get_hotel_comments(hotel_id: int):
    """指定されたホテルのコメント一覧を取得する"""
    try:
        return query_service.get_comments_by_hotel(hotel_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/hotels/{hotel_id}/statistics", response_model=HotelStatistics)
def get_hotel_stats(hotel_id: int):
    """指定されたホテルの統計情報を取得する"""
    try:
        return query_service.get_hotel_statistics(hotel_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/comments", response_model=Comment, status_code=status.HTTP_201_CREATED)
def create_comment(comment_data: CommentCreate):
    """新しいコメントを投稿する"""
    try:
        comment_id = update_service.add_comment(
            content=comment_data.content,
            hotel_id=comment_data.hotel_id,
            user_id=comment_data.user_id,
            rating=comment_data.rating
        )
        # 投稿されたコメント情報を取得して返す
        # 簡単な実装として、再度DBに問い合わせる
        # (本来はadd_commentが情報を返すべきかもしれない)
        comment_query = "SELECT c.*, u.username FROM comments c JOIN users u ON c.user_id = u.user_id WHERE c.comment_id = ?"
        new_comment_data = query_service.db_manager.execute_query(comment_query, (comment_id,))
        if not new_comment_data:
            raise HTTPException(status_code=500, detail="作成されたコメントの取得に失敗しました")
        
        return new_comment_data[0]

    except (ValueError, PermissionError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

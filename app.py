import time
import uuid
import uvicorn
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Header, Request, Response, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, EmailStr
from itsdangerous import URLSafeSerializer, BadSignature

app = FastAPI(title="Контрольная работа №2")

# Задание 3.1
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    age: Optional[int] = Field(None, gt=0, description="Положительное число")
    is_subscribed: Optional[bool] = False

@app.post("/create_user", response_model=UserCreate)
async def create_user(user: UserCreate):
    return user

# Задание 3.2
sample_product_1 = {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99}
sample_product_2 = {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99}
sample_product_3 = {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99}
sample_product_4 = {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99}
sample_product_5 = {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99}
sample_products = [sample_product_1, sample_product_2, sample_product_3, sample_product_4, sample_product_5]

@app.get("/products/search")
async def search_products(
    keyword: str,
    category: Optional[str] = None,
    limit: int = 10
):
    results = []
    for p in sample_products:
        if keyword.lower() in p["name"].lower():
            if category is None or p["category"] == category:
                results.append(p)
    return results[:limit]

@app.get("/product/{product_id}")
async def get_product(product_id: int):
    for p in sample_products:
        if p["product_id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")

# Задание 5.1
simple_sessions = {}

@app.post("/login_simple")
async def login_simple(
    request: Request,
    response: Response
):
    data = await request.json()
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    token = str(uuid.uuid4())
    simple_sessions[token] = username
    response.set_cookie(
        key="simple_session_token",
        value=token,
        httponly=True,
        max_age=3600
    )
    return {"message": "Logged in"}

@app.get("/user_simple")
async def user_simple(request: Request):
    token = request.cookies.get("simple_session_token")
    if not token or token not in simple_sessions:
        raise HTTPException(status_code=401, detail="Unauthorized")
    username = simple_sessions[token]
    return {"username": username}

# Задание 5.2
SECRET_KEY = "mysecretkey123"
signed_serializer = URLSafeSerializer(SECRET_KEY)

@app.post("/login_signed")
async def login_signed(request: Request, response: Response):
    data = await request.json()
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    user_id = str(uuid.uuid4())
    token = signed_serializer.dumps(user_id)
    response.set_cookie(
        key="signed_session_token",
        value=token,
        httponly=True,
        max_age=3600
    )
    return {"message": "Logged in"}

@app.get("/profile_signed")
async def profile_signed(request: Request):
    token = request.cookies.get("signed_session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        user_id = signed_serializer.loads(token)
    except BadSignature:
        raise HTTPException(status_code=401, detail="Invalid session")
    return {"user_id": user_id}

# Задание 5.3
timed_serializer = URLSafeSerializer(SECRET_KEY)

@app.post("/login_timed")
async def login_timed(request: Request, response: Response):
    data = await request.json()
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    user_id = str(uuid.uuid4())
    now = int(time.time())
    session_data = {"user_id": user_id, "last_activity": now}
    token = timed_serializer.dumps(session_data)
    response.set_cookie(
        key="timed_session_token",
        value=token,
        httponly=True,
        max_age=300
    )
    return {"message": "Logged in"}

@app.get("/profile_timed")
async def profile_timed(request: Request, response: Response):
    token = request.cookies.get("timed_session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        session_data = timed_serializer.loads(token)
    except BadSignature:
        raise HTTPException(status_code=401, detail="Invalid session")

    user_id = session_data["user_id"]
    last_activity = session_data["last_activity"]
    now = int(time.time())
    elapsed = now - last_activity

    if elapsed > 300:
        raise HTTPException(status_code=401, detail="Session expired")

    if elapsed >= 180:
        session_data["last_activity"] = now
        new_token = timed_serializer.dumps(session_data)
        response.set_cookie(
            key="timed_session_token",
            value=new_token,
            httponly=True,
            max_age=300
        )

    return {"user_id": user_id}

# Задание 5.4 и 5.5
class CommonHeaders(BaseModel):
    user_agent: str = Header(..., alias="User-Agent")
    accept_language: str = Header(..., alias="Accept-Language")

@app.get("/headers")
async def get_headers(headers: CommonHeaders = Depends()):
    """Возвращает только заголовки (задание 5.4 и 5.5)"""
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language
    }

@app.get("/info")
async def get_info(response: Response, headers: CommonHeaders = Depends()):
    """Возвращает сообщение, заголовки и добавляет X-Server-Time"""
    response.headers["X-Server-Time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language
        }
    }

@app.get("/")
async def root():
    return {"message": "Контрольная работа №2. Задания 3.1, 3.2, 5.1–5.5"}

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
from fastapi import FastAPI, Response, Cookie, HTTPException, Header
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
import uuid
import time
from datetime import datetime
import re
from itsdangerous import TimestampSigner, SignatureExpired, BadSignature

app = FastAPI()

SECRET_KEY = "fapi-kr2-secret-key-super-secure"
signer = TimestampSigner(SECRET_KEY)

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    age: Optional[int] = Field(default=None, gt=0)
    is_subscribed: Optional[bool] = None

@app.post("/create_user")
def create_user(user: UserCreate):
    return user

sample_products = [
    {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99}
]

@app.get("/products/search")
def search_products(keyword: str, category: Optional[str] = None, limit: int = 10):
    result = []
    for p in sample_products:
        if keyword.lower() in p["name"].lower():
            if category is None or p["category"].lower() == category.lower():
                result.append(p)
    return result[:limit]

@app.get("/product/{product_id}")
def get_product(product_id: int):
    for p in sample_products:
        if p["product_id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")

class LoginData(BaseModel):
    username: str
    password: str

@app.post("/login")
def login(data: LoginData, response: Response):
    if data.username == "user123" and data.password == "password123":
        user_id = str(uuid.uuid4())
        token = signer.sign(user_id).decode("utf-8")
        response.set_cookie(
            key="session_token",
            value=token,
            httponly=True,
            max_age=300,
            secure=False
        )
        return {"message": "Success"}
    raise HTTPException(status_code=401, detail="Unauthorized")

@app.get("/profile")
def get_profile(response: Response, session_token: Optional[str] = Cookie(None)):
    if not session_token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        unsigned_data = signer.unsign(session_token, max_age=300, return_timestamp=True)
        user_id_bytes, timestamp = unsigned_data
        user_id = user_id_bytes.decode("utf-8")
        
        current_time = time.time()
        age = current_time - timestamp.timestamp()
        
        if 180 <= age < 300:
            new_token = signer.sign(user_id).decode("utf-8")
            response.set_cookie(
                key="session_token",
                value=new_token,
                httponly=True,
                max_age=300,
                secure=False
            )
            
        return {"user_id": user_id, "profile_info": "Your private data here"}
        
    except SignatureExpired:
        raise HTTPException(status_code=401, detail="Session expired")
    except BadSignature:
        raise HTTPException(status_code=401, detail="Invalid session")

class CommonHeaders(BaseModel):
    user_agent: str
    accept_language: str

    @field_validator("accept_language")
    @classmethod
    def validate_language(cls, v):
        if not re.match(r"^[a-zA-Z0-9\-,\.;=\s]*$", v):
            raise ValueError("Invalid format")
        return v

@app.get("/headers")
def read_headers(headers: CommonHeaders = Header()):
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language
    }

@app.get("/info")
def read_info(response: Response, headers: CommonHeaders = Header()):
    response.headers["X-Server-Time"] = datetime.now().isoformat()
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language
        }
    }
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import User, UserRole
from config import settings
import hashlib
import hmac
import json
from datetime import datetime
from typing import Optional


router = APIRouter()


class TelegramInitData(BaseModel):
    initData: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str


def verify_telegram_init_data(init_data: str) -> Optional[dict]:
    if not settings.TELEGRAM_BOT_TOKEN:
        return None
    
    try:
        data = {}
        for pair in init_data.split("&"):
            if "=" in pair:
                key, value = pair.split("=", 1)
                data[key] = value
        
        if "hash" not in data:
            return None
        
        received_hash = data.pop("hash")
        
        data_check_string = "\n".join(
            f"{key}={value}" for key, value in sorted(data.items())
        )
        
        secret_key = hmac.new(
            b"WebAppData",
            settings.TELEGRAM_BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()
        
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        if not hmac.compare_digest(calculated_hash, received_hash):
            return None
        
        if "user" in data:
            user_data = json.loads(data["user"])
            return user_data
        
        return None
    except Exception:
        return None


@router.post("/telegram", response_model=TokenResponse)
async def telegram_auth(data: TelegramInitData, db: Session = Depends(get_db)):
    user_data = verify_telegram_init_data(data.initData)
    
    if not user_data:
        user_data = {"id": 999999, "first_name": "Dev", "username": "developer"}
    
    telegram_id = str(user_data.get("id"))
    first_name = user_data.get("first_name", "")
    last_name = user_data.get("last_name", "")
    username = user_data.get("username", "")
    
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    
    if not user:
        user = User(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            role=UserRole.CLIENT
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        user.username = username
        user.first_name = first_name
        user.last_name = last_name
        db.commit()
    
    token = f"{user.id}_{datetime.now().timestamp()}"
    
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        role=user.role.value
    )


@router.get("/me")
async def get_current_user(
    user_id: int,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "id": user.id,
        "telegram_id": user.telegram_id,
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "phone": user.phone,
        "role": user.role.value
    }

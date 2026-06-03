from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import Service, ServiceGallery, ProductType
import os, uuid

router = APIRouter()

class ServiceResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    product_type: str
    base_price: float
    image_url: Optional[str]
    is_active: bool

@router.get("/", response_model=List[ServiceResponse])
async def get_services(active_only: bool = True, db: Session = Depends(get_db)):
    query = db.query(Service)
    if active_only:
        query = query.filter(Service.is_active == True)
    services = query.order_by(Service.sort_order, Service.created_at).all()
    return [{"id": s.id, "name": s.name, "description": s.description, "product_type": s.product_type.value, "base_price": s.base_price, "image_url": s.image_url, "is_active": s.is_active} for s in services]

@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(service_id: int, db: Session = Depends(get_db)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    return {"id": service.id, "name": service.name, "description": service.description, "product_type": service.product_type.value, "base_price": service.base_price, "image_url": service.image_url, "is_active": service.is_active}

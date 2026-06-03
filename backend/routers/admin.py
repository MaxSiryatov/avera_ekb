from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import Order, OrderItem, OrderStatus, User, UserRole
from datetime import datetime, timedelta
import json

router = APIRouter()


# ==================== Schemas ====================

class AdminOrderItemResponse(BaseModel):
    id: int
    product_type: str
    width: float
    height: float
    quantity: int
    price: float


class AdminUserResponse(BaseModel):
    id: int
    username: str
    first_name: str
    telegram_id: str


class AdminOrderResponse(BaseModel):
    id: int
    user: AdminUserResponse
    status: str
    total_amount: float
    comment: Optional[str]
    manager_comment: Optional[str]
    delivery_address: Optional[str]
    items_count: int
    files_count: int
    created_at: str
    updated_at: str


class AdminOrderDetailResponse(BaseModel):
    id: int
    user: AdminUserResponse
    status: str
    total_amount: float
    comment: Optional[str]
    manager_comment: Optional[str]
    delivery_address: Optional[str]
    items: List[AdminOrderItemResponse]
    files: List[dict]
    status_history: List[dict]
    created_at: str
    updated_at: str


class StatusUpdateRequest(BaseModel):
    status: str
    comment: Optional[str] = None


class ManagerCommentRequest(BaseModel):
    manager_comment: str


class OrderStats(BaseModel):
    total_orders: int
    total_revenue: float
    orders_by_status: dict
    recent_orders: int  # за последние 7 дней



def order_to_admin_response(order: Order) -> dict:
    """Convert Order to admin response"""
    return {
        "id": order.id,
        "user": {
            "id": order.user.id,
            "username": order.user.username or "N/A",
            "first_name": order.user.first_name or "N/A",
            "telegram_id": order.user.telegram_id
        },
        "status": order.status.value,
        "total_amount": order.total_amount,
        "comment": order.comment,
        "manager_comment": order.manager_comment,
        "delivery_address": order.delivery_address,
        "items_count": len(order.items),
        "files_count": len(order.files),
        "created_at": str(order.created_at),
        "updated_at": str(order.updated_at) if order.updated_at else str(order.created_at)
    }


def order_to_admin_detail(order: Order) -> dict:
    """Convert Order to admin detail response"""
    return {
        "id": order.id,
        "user": {
            "id": order.user.id,
            "username": order.user.username or "N/A",
            "first_name": order.user.first_name or "N/A",
            "telegram_id": order.user.telegram_id
        },
        "status": order.status.value,
        "total_amount": order.total_amount,
        "comment": order.comment,
        "manager_comment": order.manager_comment,
        "delivery_address": order.delivery_address,
        "items": [
            {
                "id": item.id,
                "product_type": item.product_type.value,
                "width": item.width,
                "height": item.height,
                "quantity": item.quantity,
                "price": item.price
            }
            for item in order.items
        ],
        "files": [
            {
                "id": f.id,
                "filename": f.filename,
                "file_size": f.file_size,
                "url": f"/uploads/{f.file_path.split('/')[-1]}"
            }
            for f in order.files
        ],
        "status_history": [
            {
                "id": h.id,
                "old_status": h.old_status.value if h.old_status else None,
                "new_status": h.new_status.value,
                "comment": h.comment,
                "changed_by": h.changed_by,
                "created_at": str(h.created_at)
            }
            for h in sorted(order.status_history, key=lambda x: x.created_at)
        ],
        "created_at": str(order.created_at),
        "updated_at": str(order.updated_at) if order.updated_at else str(order.created_at)
    }


# ==================== Endpoints ====================

@router.get("/orders", response_model=List[AdminOrderResponse])
async def get_all_orders(
    status: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),  # поиск по комментарию или адресу
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Get all orders with filtering and pagination (admin only)"""
    query = db.query(Order)
    
    # Filters
    if status:
        query = query.filter(Order.status == OrderStatus(status))
    
    if user_id:
        query = query.filter(Order.user_id == user_id)
    
    if search:
        query = query.filter(
            (Order.comment.ilike(f"%{search}%")) |
            (Order.delivery_address.ilike(f"%{search}%"))
        )
    
    # Sorting
    if sort_by == "created_at":
        column = Order.created_at
    elif sort_by == "total_amount":
        column = Order.total_amount
    elif sort_by == "status":
        column = Order.status
    else:
        column = Order.created_at
    
    if sort_order == "asc":
        query = query.order_by(column.asc())
    else:
        query = query.order_by(column.desc())
    
    # Join with user for response (before pagination)
    query = query.join(User)
    
    # Pagination
    query = query.offset(offset).limit(limit)
    
    orders = query.all()
    return [order_to_admin_response(order) for order in orders]


@router.get("/orders/{order_id}", response_model=AdminOrderDetailResponse)
async def get_order_detail(
    order_id: int,
    db: Session = Depends(get_db)
):
    """Get order detail with all relations (admin only)"""
    order = db.query(Order).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return order_to_admin_detail(order)


@router.patch("/orders/{order_id}/status", response_model=AdminOrderDetailResponse)
async def update_order_status_admin(
    order_id: int,
    status_update: StatusUpdateRequest,
    admin_user_id: int,  # ID админа/менеджера который изменил
    db: Session = Depends(get_db)
):
    """Update order status (admin only)"""
    order = db.query(Order).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    try:
        new_status = OrderStatus(status_update.status)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    old_status = order.status
    order.status = new_status
    order.updated_at = datetime.now()
    
    # Log status change
    from routers import orders as orders_module
    orders_module.log_status_change(db, order, old_status, new_status, status_update.comment, admin_user_id)
    
    db.commit()
    db.refresh(order)
    
    return order_to_admin_detail(order)


@router.put("/orders/{order_id}/manager-comment", response_model=AdminOrderDetailResponse)
async def update_manager_comment(
    order_id: int,
    comment_data: ManagerCommentRequest,
    db: Session = Depends(get_db)
):
    """Update manager comment (admin only)"""
    order = db.query(Order).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    order.manager_comment = comment_data.manager_comment
    order.updated_at = datetime.now()
    
    db.commit()
    db.refresh(order)
    
    return order_to_admin_detail(order)


@router.get("/stats", response_model=OrderStats)
async def get_statistics(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get orders statistics (admin only)"""
    # Total orders
    total_orders = db.query(Order).count()
    
    # Total revenue
    total_revenue = db.query(Order).filter(
        Order.status.notin_([OrderStatus.DRAFT, OrderStatus.CANCELLED])
    ).with_entities(Order.total_amount).scalar() or 0.0
    
    # Orders by status
    orders_by_status = {}
    for status in OrderStatus:
        count = db.query(Order).filter(Order.status == status).count()
        orders_by_status[status.value] = count
    
    # Recent orders (last 7 days)
    seven_days_ago = datetime.now() - timedelta(days=7)
    recent_orders = db.query(Order).filter(
        Order.created_at >= seven_days_ago
    ).count()
    
    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "orders_by_status": orders_by_status,
        "recent_orders": recent_orders
    }


@router.get("/users", response_model=List[AdminUserResponse])
async def get_all_users(
    role: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get all users with filtering (admin only)"""
    query = db.query(User)
    
    if role:
        query = query.filter(User.role == UserRole(role))
    
    if search:
        query = query.filter(
            (User.username.ilike(f"%{search}%")) |
            (User.first_name.ilike(f"%{search}%")) |
            (User.telegram_id.ilike(f"%{search}%"))
        )
    
    users = query.all()
    return [
        {
            "id": u.id,
            "username": u.username or "N/A",
            "first_name": u.first_name or "N/A",
            "telegram_id": u.telegram_id
        }
        for u in users
    ]

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import Order, OrderItem, OrderStatus, OrderStatusHistory, ProductType, MaterialType, PrintType, BacklightType, UploadedFile
import os
import uuid
from datetime import datetime


router = APIRouter()


# ==================== Schemas ====================

class OrderItemCreate(BaseModel):
    product_type: ProductType
    width: float
    height: float
    thickness: float = 0.0
    material: MaterialType
    print_type: PrintType
    backlight: BacklightType = BacklightType.NONE
    mounting: bool = False
    quantity: int = 1
    price: float


class OrderItemUpdate(BaseModel):
    width: Optional[float] = None
    height: Optional[float] = None
    thickness: Optional[float] = None
    material: Optional[MaterialType] = None
    print_type: Optional[PrintType] = None
    backlight: Optional[BacklightType] = None
    mounting: Optional[bool] = None
    quantity: Optional[int] = None


class OrderCreate(BaseModel):
    comment: Optional[str] = None
    delivery_address: Optional[str] = None
    items: List[OrderItemCreate] = []


class OrderUpdate(BaseModel):
    comment: Optional[str] = None
    delivery_address: Optional[str] = None
    manager_comment: Optional[str] = None


class OrderItemResponse(BaseModel):
    id: int
    product_type: str
    width: float
    height: float
    thickness: float
    material: str
    print_type: str
    backlight: str
    mounting: bool
    quantity: int
    price: float
    created_at: str


class FileResponse(BaseModel):
    id: int
    filename: str
    file_size: int
    file_type: str
    url: str
    created_at: str


class StatusHistoryResponse(BaseModel):
    id: int
    old_status: Optional[str]
    new_status: str
    comment: Optional[str]
    created_at: str


class OrderResponse(BaseModel):
    id: int
    user_id: int
    status: str
    total_amount: float
    comment: Optional[str]
    manager_comment: Optional[str]
    delivery_address: Optional[str]
    items: List[OrderItemResponse]
    files: List[FileResponse]
    status_history: List[StatusHistoryResponse]
    created_at: str
    updated_at: str




def order_to_response(order: Order) -> dict:
    """Convert Order model to response dict"""
    return {
        "id": order.id,
        "user_id": order.user_id,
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
                "thickness": item.thickness,
                "material": item.material.value,
                "print_type": item.print_type.value,
                "backlight": item.backlight.value,
                "mounting": item.mounting,
                "quantity": item.quantity,
                "price": item.price,
                "created_at": str(item.created_at)
            }
            for item in order.items
        ],
        "files": [
            {
                "id": f.id,
                "filename": f.filename,
                "file_size": f.file_size,
                "file_type": f.file_type,
                "url": f"/uploads/{os.path.basename(f.file_path)}",
                "created_at": str(f.created_at)
            }
            for f in order.files
        ],
        "status_history": [
            {
                "id": h.id,
                "old_status": h.old_status.value if h.old_status else None,
                "new_status": h.new_status.value,
                "comment": h.comment,
                "created_at": str(h.created_at)
            }
            for h in sorted(order.status_history, key=lambda x: x.created_at)
        ],
        "created_at": str(order.created_at),
        "updated_at": str(order.updated_at) if order.updated_at else str(order.created_at)
    }


def log_status_change(db: Session, order: Order, old_status: Optional[OrderStatus], 
                      new_status: OrderStatus, comment: Optional[str] = None, 
                      changed_by: Optional[int] = None):
    """Log status change to history"""
    history = OrderStatusHistory(
        order_id=order.id,
        old_status=old_status,
        new_status=new_status,
        comment=comment,
        changed_by=changed_by
    )
    db.add(history)
    db.commit()


# ==================== Endpoints ====================

@router.post("/", response_model=OrderResponse)
async def create_order(
    comment: Optional[str] = Form(None),
    delivery_address: Optional[str] = Form(None),
    items: str = Form(...),  # JSON string
    user_id: str = Form(...),  # Get from FormData as string
    files: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db)
):
    """Create a new order with optional files"""
    import json
    
    # Parse user_id
    try:
        user_id_int = int(user_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid user_id")
    
    # Parse items from JSON string
    try:
        items_data = json.loads(items)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid items JSON")
    
    order = Order(
        user_id=user_id_int,
        status=OrderStatus.DRAFT,
        comment=comment,
        delivery_address=delivery_address,
        total_amount=0.0
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    
    # Add order items
    total = 0.0
    for item_data in items_data:
        item = OrderItem(
            order_id=order.id,
            product_type=item_data["product_type"],
            width=item_data["width"],
            height=item_data["height"],
            thickness=item_data.get("thickness", 0.0),
            material=item_data["material"],
            print_type=item_data["print_type"],
            backlight=item_data.get("backlight", "none"),
            mounting=item_data.get("mounting", False),
            quantity=item_data.get("quantity", 1),
            price=item_data["price"]
        )
        db.add(item)
        total += item_data["price"] * item_data.get("quantity", 1)
    
    order.total_amount = total
    
    # Process files
    allowed_extensions = {".jpg", ".jpeg", ".png", ".pdf", ".ai", ".cdr", ".svg", ".tiff", ".dwg"}
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    for file in files:
        if file.filename:
            ext = os.path.splitext(file.filename)[1].lower()
            if ext in allowed_extensions:
                unique_filename = f"{uuid.uuid4()}{ext}"
                file_path = os.path.join(upload_dir, unique_filename)
                
                content = await file.read()
                file_size = len(content)
                
                if file_size <= 50 * 1024 * 1024:  # 50 MB
                    with open(file_path, "wb") as f:
                        f.write(content)
                    
                    db_file = UploadedFile(
                        order_id=order.id,
                        user_id=user_id_int,
                        filename=file.filename,
                        file_path=file_path,
                        file_size=file_size,
                        file_type=ext
                    )
                    db.add(db_file)
    
    # Log initial status
    log_status_change(db, order, None, OrderStatus.DRAFT, "Заказ создан")
    
    db.commit()
    db.refresh(order)
    
    return order_to_response(order)


@router.post("/simple", response_model=OrderResponse)
async def create_order_json(
    order_data: OrderCreate,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Create a new order (JSON format, no files)"""
    order = Order(
        user_id=user_id,
        status=OrderStatus.DRAFT,
        comment=order_data.comment,
        delivery_address=order_data.delivery_address,
        total_amount=0.0
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    
    # Add order items
    total = 0.0
    for item_data in order_data.items:
        item = OrderItem(
            order_id=order.id,
            product_type=item_data.product_type,
            width=item_data.width,
            height=item_data.height,
            thickness=item_data.thickness,
            material=item_data.material,
            print_type=item_data.print_type,
            backlight=item_data.backlight,
            mounting=item_data.mounting,
            quantity=item_data.quantity,
            price=item_data.price
        )
        db.add(item)
        total += item_data.price * item_data.quantity
    
    order.total_amount = total
    
    # Log initial status
    log_status_change(db, order, None, OrderStatus.DRAFT, "Заказ создан")
    
    db.commit()
    db.refresh(order)
    
    return order_to_response(order)


@router.get("/", response_model=List[OrderResponse])
async def get_orders(
    user_id: int,
    status: Optional[str] = None,
    sort_by: str = "created_at",  # created_at, total_amount, status
    sort_order: str = "desc",  # asc, desc
    db: Session = Depends(get_db)
):
    """Get all orders for user with optional filtering and sorting"""
    query = db.query(Order).filter(Order.user_id == user_id)
    
    if status:
        query = query.filter(Order.status == OrderStatus(status))
    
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
    
    orders = query.all()
    return [order_to_response(order) for order in orders]


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get order by ID with items, files and status history"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return order_to_response(order)


@router.put("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: int,
    user_id: int,
    order_update: OrderUpdate,
    db: Session = Depends(get_db)
):
    """Update order details (comment, delivery address)"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Update fields
    if order_update.comment is not None:
        order.comment = order_update.comment
    if order_update.delivery_address is not None:
        order.delivery_address = order_update.delivery_address
    if order_update.manager_comment is not None:
        order.manager_comment = order_update.manager_comment
    
    order.updated_at = datetime.now()
    db.commit()
    db.refresh(order)
    
    return order_to_response(order)


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    user_id: int,
    status: OrderStatus,
    comment: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Update order status with history logging"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    old_status = order.status
    order.status = status
    order.updated_at = datetime.now()
    
    # Log status change
    log_status_change(db, order, old_status, status, comment, user_id)
    
    db.commit()
    db.refresh(order)
    
    return order_to_response(order)


@router.post("/{order_id}/items", response_model=OrderResponse)
async def add_item_to_order(
    order_id: int,
    user_id: int,
    item_data: OrderItemCreate,
    db: Session = Depends(get_db)
):
    """Add item to existing order"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.status != OrderStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Can only add items to draft orders")
    
    item = OrderItem(
        order_id=order.id,
        product_type=item_data.product_type,
        width=item_data.width,
        height=item_data.height,
        thickness=item_data.thickness,
        material=item_data.material,
        print_type=item_data.print_type,
        backlight=item_data.backlight,
        mounting=item_data.mounting,
        quantity=item_data.quantity,
        price=item_data.price
    )
    db.add(item)
    
    # Recalculate total
    order.total_amount += item_data.price * item_data.quantity
    order.updated_at = datetime.now()
    
    db.commit()
    db.refresh(order)
    
    return order_to_response(order)


@router.delete("/{order_id}/items/{item_id}", response_model=OrderResponse)
async def remove_item_from_order(
    order_id: int,
    item_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Remove item from order"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.status != OrderStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Can only remove items from draft orders")
    
    item = db.query(OrderItem).filter(
        OrderItem.id == item_id,
        OrderItem.order_id == order_id
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    # Subtract from total
    order.total_amount -= item.price * item.quantity
    order.updated_at = datetime.now()
    
    db.delete(item)
    db.commit()
    db.refresh(order)
    
    return order_to_response(order)


@router.post("/{order_id}/files", response_model=dict)
async def upload_order_file(
    order_id: int,
    user_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload file (layout/mockup) to order"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Validate file extension
    allowed_extensions = {".jpg", ".jpeg", ".png", ".pdf", ".ai", ".cdr", ".svg", ".tiff", ".dwg"}
    ext = os.path.splitext(file.filename)[1].lower()
    
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Create uploads directory
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(upload_dir, unique_filename)
    
    # Save file
    content = await file.read()
    file_size = len(content)
    
    if file_size > 50 * 1024 * 1024:  # 50 MB
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    # Save to database
    db_file = UploadedFile(
        order_id=order.id,
        user_id=user_id,
        filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        file_type=ext
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    
    return {
        "id": db_file.id,
        "filename": db_file.filename,
        "file_size": db_file.file_size,
        "url": f"/uploads/{unique_filename}",
        "message": "File uploaded successfully"
    }


@router.delete("/{order_id}")
async def delete_order(
    order_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Delete order (only draft or cancelled)"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.status not in [OrderStatus.DRAFT, OrderStatus.CANCELLED]:
        raise HTTPException(
            status_code=400,
            detail="Can only delete draft or cancelled orders"
        )
    
    db.delete(order)
    db.commit()
    
    return {"message": "Order deleted"}


@router.post("/{order_id}/submit", response_model=OrderResponse)
async def submit_order(
    order_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Submit order for confirmation (change status from DRAFT to PENDING)"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.status != OrderStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Only draft orders can be submitted")
    
    if not order.items:
        raise HTTPException(status_code=400, detail="Order must have at least one item")
    
    old_status = order.status
    order.status = OrderStatus.PENDING
    order.updated_at = datetime.now()
    
    log_status_change(db, order, old_status, OrderStatus.PENDING, "Заказ отправлен на подтверждение", user_id)
    
    db.commit()
    db.refresh(order)
    
    return order_to_response(order)

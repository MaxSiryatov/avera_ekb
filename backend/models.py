from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from database import Base


class UserRole(str, enum.Enum):
    CLIENT = "client"
    MANAGER = "manager"
    ADMIN = "admin"


class OrderStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING = "pending"
    IN_PRODUCTION = "in_production"
    READY = "ready"
    INSTALLED = "installed"
    CANCELLED = "cancelled"


class ProductType(str, enum.Enum):
    SIGN = "sign"
    BANNER = "banner"
    LIGHTBOX = "lightbox"
    PLATE = "plate"
    VOLUMETRIC_LETTERS = "volumetric_letters"


class MaterialType(str, enum.Enum):
    PVC = "pvc"
    ACRYLIC = "acrylic"
    PLASTIC = "plastic"
    COMPOSITE = "composite"


class PrintType(str, enum.Enum):
    SOLVENT = "solvent"
    UV = "uv"
    INTERIOR = "interior"


class BacklightType(str, enum.Enum):
    NONE = "none"
    LED = "led"
    NEON = "neon"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, index=True)
    first_name = Column(String)
    last_name = Column(String)
    phone = Column(String)
    role = Column(Enum(UserRole), default=UserRole.CLIENT)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    orders = relationship("Order", back_populates="user")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(Enum(OrderStatus), default=OrderStatus.DRAFT)
    total_amount = Column(Float, default=0.0)
    comment = Column(Text)
    delivery_address = Column(String)
    manager_comment = Column(Text)  # Комментарий менеджера
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    status_history = relationship("OrderStatusHistory", back_populates="order", cascade="all, delete-orphan")
    files = relationship("UploadedFile", back_populates="order")


class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    old_status = Column(Enum(OrderStatus))
    new_status = Column(Enum(OrderStatus), nullable=False)
    comment = Column(Text)  # Комментарий к изменению статуса
    changed_by = Column(Integer, ForeignKey("users.id"))  # Кто изменил
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    order = relationship("Order", back_populates="status_history")
    changer = relationship("User")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_type = Column(Enum(ProductType), nullable=False)
    width = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    thickness = Column(Float, default=0.0)
    material = Column(Enum(MaterialType), nullable=False)
    print_type = Column(Enum(PrintType), nullable=False)
    backlight = Column(Enum(BacklightType), default=BacklightType.NONE)
    mounting = Column(Boolean, default=False)
    quantity = Column(Integer, default=1)
    price = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    order = relationship("Order", back_populates="items")


class Calculation(Base):
    __tablename__ = "calculations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    product_type = Column(Enum(ProductType), nullable=False)
    width = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    thickness = Column(Float, default=0.0)
    material = Column(Enum(MaterialType), nullable=False)
    print_type = Column(Enum(PrintType), nullable=False)
    backlight = Column(Enum(BacklightType), default=BacklightType.NONE)
    mounting = Column(Boolean, default=False)
    quantity = Column(Integer, default=1)
    total_price = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    material_type = Column(Enum(MaterialType), nullable=False)
    price_per_sqm = Column(Float, nullable=False)
    coefficient = Column(Float, default=1.0)
    is_active = Column(Boolean, default=True)


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer)
    file_type = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User")
    order = relationship("Order")


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    product_type = Column(Enum(ProductType), nullable=False)
    base_price = Column(Float, default=0.0)
    image_url = Column(String)  # URL изображения услуги
    is_active = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    gallery = relationship("ServiceGallery", back_populates="service", cascade="all, delete-orphan")


class ServiceGallery(Base):
    __tablename__ = "service_gallery"

    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    image_path = Column(String, nullable=False)
    image_url = Column(String)
    caption = Column(String)  # Описание фото
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    service = relationship("Service", back_populates="gallery")

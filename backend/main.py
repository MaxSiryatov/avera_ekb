from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from database import engine, Base
from config import settings

from models import User, Order, OrderItem, OrderStatusHistory, Calculation, ProductType, Material, UploadedFile, Service, ServiceGallery

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Avera EKB API",
    description="API для Telegram Mini App компании Avera (наружная реклама)",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/")
async def root():
    return {
        "message": "Avera EKB API",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}


from routers import auth, users, orders, calculations, files, admin, services

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(orders.router, prefix="/api/orders", tags=["Orders"])
app.include_router(calculations.router, prefix="/api/calculations", tags=["Calculations"])
app.include_router(files.router, prefix="/api/files", tags=["Files"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(services.router, prefix="/api/services", tags=["Services"])

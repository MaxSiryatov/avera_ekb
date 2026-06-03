from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
from models import Calculation, ProductType, MaterialType, PrintType, BacklightType


router = APIRouter()


BASE_PRICES = {
    ProductType.SIGN: 5000,
    ProductType.BANNER: 2500,
    ProductType.LIGHTBOX: 8000,
    ProductType.PLATE: 1500,
    ProductType.VOLUMETRIC_LETTERS: 12000,
}

MATERIAL_COEFFICIENTS = {
    MaterialType.PVC: 1.0,
    MaterialType.ACRYLIC: 1.5,
    MaterialType.PLASTIC: 1.2,
    MaterialType.COMPOSITE: 2.0,
}

PRINT_COEFFICIENTS = {
    PrintType.SOLVENT: 1.0,
    PrintType.UV: 1.8,
    PrintType.INTERIOR: 1.5,
}

BACKLIGHT_PRICES = {
    BacklightType.NONE: 0,
    BacklightType.LED: 3000,
    BacklightType.NEON: 5000,
}

MOUNTING_PRICE = 2000


class CalculationRequest(BaseModel):
    product_type: ProductType
    width: float
    height: float
    thickness: float = 0.0
    material: MaterialType
    print_type: PrintType
    backlight: BacklightType = BacklightType.NONE
    mounting: bool = False
    quantity: int = 1


class CalculationResponse(BaseModel):
    product_type: str
    width: float
    height: float
    thickness: float
    material: str
    print_type: str
    backlight: str
    mounting: bool
    quantity: int
    area_sqm: float
    base_price: float
    material_price: float
    print_price: float
    backlight_price: float
    mounting_price: float
    subtotal: float
    total: float
    details: str


def calculate_price(request: CalculationRequest) -> CalculationResponse:
    """Calculate price based on parameters"""
    area_sqm = (request.width / 100) * (request.height / 100)
    base_price = BASE_PRICES[request.product_type] * area_sqm
    material_price = base_price * MATERIAL_COEFFICIENTS[request.material]
    print_price = material_price * PRINT_COEFFICIENTS[request.print_type]
    backlight_price = BACKLIGHT_PRICES[request.backlight] * area_sqm
    mounting_price = MOUNTING_PRICE if request.mounting else 0
    subtotal = print_price + backlight_price + mounting_price
    total = subtotal * request.quantity
    
    details = (
        f"{request.product_type.value}: {request.width}x{request.height} см, "
        f"{request.material.value}, {request.print_type.value}"
    )
    if request.backlight != BacklightType.NONE:
        details += f", {request.backlight.value}"
    if request.mounting:
        details += ", монтаж включен"
    
    return CalculationResponse(
        product_type=request.product_type.value,
        width=request.width,
        height=request.height,
        thickness=request.thickness,
        material=request.material.value,
        print_type=request.print_type.value,
        backlight=request.backlight.value,
        mounting=request.mounting,
        quantity=request.quantity,
        area_sqm=round(area_sqm, 2),
        base_price=round(base_price, 2),
        material_price=round(material_price, 2),
        print_price=round(print_price, 2),
        backlight_price=round(backlight_price, 2),
        mounting_price=round(mounting_price, 2),
        subtotal=round(subtotal, 2),
        total=round(total, 2),
        details=details
    )


@router.post("/calculate", response_model=CalculationResponse)
async def calculate(request: CalculationRequest):
    """Calculate cost for a product"""
    return calculate_price(request)


@router.post("/save")
async def save_calculation(
    request: CalculationRequest,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Save calculation to history"""
    result = calculate_price(request)
    
    calculation = Calculation(
        user_id=user_id,
        product_type=request.product_type,
        width=request.width,
        height=request.height,
        thickness=request.thickness,
        material=request.material,
        print_type=request.print_type,
        backlight=request.backlight,
        mounting=request.mounting,
        quantity=request.quantity,
        total_price=result.total
    )
    
    db.add(calculation)
    db.commit()
    db.refresh(calculation)
    
    return {
        "id": calculation.id,
        "calculation": result,
        "message": "Расчет сохранен"
    }


@router.get("/history")
async def get_calculation_history(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get user's calculation history"""
    calculations = db.query(Calculation).filter(
        Calculation.user_id == user_id
    ).order_by(Calculation.created_at.desc()).limit(20).all()
    
    return [
        {
            "id": c.id,
            "product_type": c.product_type.value,
            "dimensions": f"{c.width}x{c.height} см",
            "total_price": c.total_price,
            "created_at": str(c.created_at)
        }
        for c in calculations
    ]

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import Optional
import os
import uuid
from database import get_db
from models import UploadedFile


router = APIRouter()


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".ai", ".cdr", ".svg", ".tiff"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


def get_file_extension(filename: str) -> str:
    """Get file extension"""
    return os.path.splitext(filename)[1].lower()


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user_id: int = None,
    order_id: int = None,
    db: Session = Depends(get_db)
):
    """Upload a file (layout, mockup, etc.)"""
    ext = get_file_extension(file.filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(upload_dir, unique_filename)
    
    try:
        content = await file.read()
        file_size = len(content)
        
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File too large (max 50MB)")
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        db_file = UploadedFile(
            user_id=user_id or 0,
            order_id=order_id,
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
            "filename": file.filename,
            "file_path": file_path,
            "file_size": file_size,
            "file_type": ext,
            "url": f"/uploads/{unique_filename}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/")
async def get_files(
    user_id: int,
    order_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get user's uploaded files"""
    query = db.query(UploadedFile).filter(UploadedFile.user_id == user_id)
    
    if order_id:
        query = query.filter(UploadedFile.order_id == order_id)
    
    files = query.order_by(UploadedFile.created_at.desc()).all()
    
    return [
        {
            "id": f.id,
            "filename": f.filename,
            "file_path": f.file_path,
            "file_size": f.file_size,
            "file_type": f.file_type,
            "order_id": f.order_id,
            "created_at": str(f.created_at),
            "url": f"/uploads/{os.path.basename(f.file_path)}"
        }
        for f in files
    ]


@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Delete uploaded file"""
    file = db.query(UploadedFile).filter(
        UploadedFile.id == file_id,
        UploadedFile.user_id == user_id
    ).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    if os.path.exists(file.file_path):
        os.remove(file.file_path)
    
    db.delete(file)
    db.commit()
    
    return {"message": "File deleted"}

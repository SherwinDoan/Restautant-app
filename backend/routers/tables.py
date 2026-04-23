from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from models import Table, TableStatus, get_db
from schemas import TableCreate, TableStatusUpdate, TableOut, TableUpdate

router = APIRouter(prefix="/tables", tags=["tables"])


@router.get("/availability")
def get_table_availability(db: Session = Depends(get_db)):
    """Kiểm tra tình trạng bàn — dùng cho trang khách hàng"""
    all_tables = db.query(Table).all()
    total = len(all_tables)
    available = sum(1 for t in all_tables if t.status == TableStatus.available)
    return {
        "total_count": total,
        "available_count": available,
        "occupied_count": sum(1 for t in all_tables if t.status == TableStatus.occupied),
        "reserved_count": sum(1 for t in all_tables if t.status == TableStatus.reserved),
        "is_full": available == 0 and total > 0,
    }


@router.get("", response_model=List[TableOut])
def get_tables(db: Session = Depends(get_db)):
    return db.query(Table).order_by(Table.number).all()


@router.get("/{table_id}", response_model=TableOut)
def get_table(table_id: int, db: Session = Depends(get_db)):
    table = db.query(Table).filter(Table.id == table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn")
    return table


@router.post("", response_model=TableOut)
def create_table(data: TableCreate, db: Session = Depends(get_db)):
    table = Table(**data.model_dump())
    db.add(table)
    db.commit()
    db.refresh(table)
    return table


@router.patch("/{table_id}/status", response_model=TableOut)
def update_table_status(table_id: int, data: TableStatusUpdate, db: Session = Depends(get_db)):
    table = db.query(Table).filter(Table.id == table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn")
    table.status = data.status
    db.commit()
    db.refresh(table)
    return table


@router.patch("/{table_id}")
def update_table(table_id: int, data: TableUpdate, db: Session = Depends(get_db)):
    table = db.query(Table).filter(Table.id == table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn")
    
    # Check duplicate number if changed
    if data.number is not None and data.number != table.number:
        existing = db.query(Table).filter(Table.number == data.number).first()
        if existing:
            raise HTTPException(status_code=400, detail="Số bàn này đã tồn tại")
        table.number = data.number
        
    if data.capacity is not None:
        table.capacity = data.capacity
    if data.location is not None:
        table.location = data.location
        
    db.commit()
    db.refresh(table)
    return table


@router.delete("/{table_id}")
def delete_table(table_id: int, db: Session = Depends(get_db)):
    table = db.query(Table).filter(Table.id == table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn")
    db.delete(table)
    db.commit()
    return {"message": "Đã xóa bàn"}

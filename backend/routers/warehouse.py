"""
Warehouse Router
- API cho Kitchen Display System (KDS)
- Trừ nguyên liệu khi chef xác nhận đơn
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from models import (
    Ingredient, MenuItemIngredient, InventoryTransaction,
    InventoryTransactionType, MenuItem, get_db
)

router = APIRouter(prefix="/warehouse", tags=["warehouse"])


class DeductIngredientsRequest(BaseModel):
    menu_item_id: int
    quantity: float = 1.0


def _refresh_menu_item_availability(menu_item_id: int, db: Session):
    """Kiểm tra tất cả nguyên liệu của món, cập nhật is_available"""
    links = db.query(MenuItemIngredient).filter(
        MenuItemIngredient.menu_item_id == menu_item_id
    ).all()

    if not links:
        return

    can_serve = all(
        link.ingredient.quantity >= link.quantity_needed
        for link in links
        if link.ingredient and link.ingredient.is_active
    )

    item = db.query(MenuItem).filter(MenuItem.id == menu_item_id).first()
    if item:
        item.is_available = can_serve


@router.post("/deduct-ingredients")
def deduct_ingredients(data: DeductIngredientsRequest, db: Session = Depends(get_db)):
    """
    KDS Endpoint - Chef xác nhận đơn hàng
    Tự động trừ nguyên liệu theo công thức
    
    Request:
    {
        "menu_item_id": 1,
        "quantity": 2
    }
    
    Response:
    {
        "success": true,
        "message": "✅ Đã trừ nguyên liệu cho 2 phần"
    }
    """
    # Tìm công thức của món ăn
    links = db.query(MenuItemIngredient).filter(
        MenuItemIngredient.menu_item_id == data.menu_item_id
    ).all()
    
    if not links:
        raise HTTPException(
            status_code=400, 
            detail=f"❌ Không tìm thấy công thức cho món ID {data.menu_item_id}"
        )
    
    # Kiểm tra có đủ nguyên liệu không
    for link in links:
        ingredient = db.query(Ingredient).filter(
            Ingredient.id == link.ingredient_id
        ).first()
        if not ingredient:
            continue
        
        qty_needed = link.quantity_needed * data.quantity
        if ingredient.quantity < qty_needed:
            raise HTTPException(
                status_code=400,
                detail=f"❌ Không đủ {ingredient.name} ({ingredient.unit}). Cần {qty_needed} nhưng chỉ còn {ingredient.quantity}"
            )
    
    # Thực hiện trừ kho
    for link in links:
        ingredient = db.query(Ingredient).filter(
            Ingredient.id == link.ingredient_id
        ).first()
        if not ingredient:
            continue
        
        qty_to_deduct = link.quantity_needed * data.quantity
        qty_before = ingredient.quantity
        ingredient.quantity = max(0.0, ingredient.quantity - qty_to_deduct)
        qty_after = ingredient.quantity
        
        # Ghi lịch sử xuất kho
        tx = InventoryTransaction(
            ingredient_id=ingredient.id,
            transaction_type=InventoryTransactionType.stock_out,
            quantity_change=-qty_to_deduct,
            quantity_before=qty_before,
            quantity_after=qty_after,
            reason=f"Xuất kho từ KDS - Chef xác nhận",
            performed_by="Kitchen Display System"
        )
        db.add(tx)
    
    # Cập nhật is_available của món ăn
    _refresh_menu_item_availability(data.menu_item_id, db)
    
    db.commit()
    
    return {
        "success": True,
        "message": f"✅ Đã trừ nguyên liệu cho {data.quantity} phần",
        "menu_item_id": data.menu_item_id,
        "quantity": data.quantity
    }


@router.get("/stats")
def get_warehouse_stats(db: Session = Depends(get_db)):
    """Thống kê kho hàng"""
    all_ing = db.query(Ingredient).filter(Ingredient.is_active == True).all()
    total = len(all_ing)
    low_stock = sum(1 for i in all_ing if i.quantity <= i.low_stock_threshold)
    out_of_stock = sum(1 for i in all_ing if i.quantity <= 0)
    
    return {
        "total_ingredients": total,
        "low_stock_count": low_stock,
        "out_of_stock_count": out_of_stock,
    }

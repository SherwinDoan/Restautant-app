"""
Inventory / Warehouse Router
- Quản lý nguyên liệu kho
- Nhập kho thủ công
- Xuất kho tự động khi admin duyệt đơn
- Cập nhật is_available của món ăn real-time
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from models import (
    Ingredient, MenuItemIngredient, InventoryTransaction,
    InventoryTransactionType, MenuItem, get_db
)

router = APIRouter(prefix="/inventory", tags=["inventory"])


# ─── Pydantic Schemas ────────────────────────────────────────────────────────

class IngredientCreate(BaseModel):
    name: str
    unit: str = "kg"
    quantity: float = 0.0
    low_stock_threshold: float = 0.0
    description: Optional[str] = None

class IngredientUpdate(BaseModel):
    name: Optional[str] = None
    unit: Optional[str] = None
    low_stock_threshold: Optional[float] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class StockInRequest(BaseModel):
    quantity: float
    reason: Optional[str] = None
    performed_by: Optional[str] = "Warehouse Manager"

class AdjustRequest(BaseModel):
    new_quantity: float
    reason: Optional[str] = None
    performed_by: Optional[str] = "Warehouse Manager"

class MenuIngredientCreate(BaseModel):
    menu_item_id: int
    ingredient_id: int
    quantity_needed: float

class MenuIngredientUpdate(BaseModel):
    quantity_needed: float


# ─── Helper: Kiểm tra và cập nhật is_available của món ─────────────────────

def _refresh_menu_item_availability(menu_item_id: int, db: Session):
    """Kiểm tra tất cả nguyên liệu của món, cập nhật is_available"""
    links = db.query(MenuItemIngredient).filter(
        MenuItemIngredient.menu_item_id == menu_item_id
    ).all()

    if not links:
        # Không có công thức → không kiểm soát
        return

    can_serve = all(
        link.ingredient.quantity >= link.quantity_needed
        for link in links
        if link.ingredient and link.ingredient.is_active
    )

    item = db.query(MenuItem).filter(MenuItem.id == menu_item_id).first()
    if item:
        item.is_available = can_serve


def refresh_all_menu_availability(db: Session):
    """Cập nhật lại is_available cho tất cả món có công thức"""
    all_links = db.query(MenuItemIngredient).all()
    affected_ids = set(link.menu_item_id for link in all_links)
    for mid in affected_ids:
        _refresh_menu_item_availability(mid, db)


def deduct_inventory_for_order(order_id: int, order_items, db: Session):
    """
    Tự động xuất kho khi admin duyệt đơn.
    order_items: list of OrderItem objects
    """
    for order_item in order_items:
        links = db.query(MenuItemIngredient).filter(
            MenuItemIngredient.menu_item_id == order_item.menu_item_id
        ).all()

        for link in links:
            ingredient = db.query(Ingredient).filter(
                Ingredient.id == link.ingredient_id
            ).first()
            if not ingredient:
                continue

            qty_to_deduct = link.quantity_needed * order_item.quantity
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
                reason=f"Xuất kho tự động - Đơn hàng #{order_id}",
                order_id=order_id,
                performed_by="Hệ thống"
            )
            db.add(tx)

    # Cập nhật lại availability của tất cả món bị ảnh hưởng
    refresh_all_menu_availability(db)


# ─── CRUD Nguyên Liệu ────────────────────────────────────────────────────────

@router.get("/ingredients")
def get_ingredients(
    active_only: bool = False,
    low_stock: bool = False,
    db: Session = Depends(get_db)
):
    q = db.query(Ingredient)
    if active_only:
        q = q.filter(Ingredient.is_active == True)
    ingredients = q.order_by(Ingredient.name).all()

    result = []
    for ing in ingredients:
        low = ing.quantity <= ing.low_stock_threshold
        if low_stock and not low:
            continue
        result.append({
            "id": ing.id,
            "name": ing.name,
            "unit": ing.unit,
            "quantity": ing.quantity,
            "low_stock_threshold": ing.low_stock_threshold,
            "description": ing.description,
            "is_active": ing.is_active,
            "is_low_stock": low,
            "created_at": ing.created_at,
            "updated_at": ing.updated_at,
        })
    return result


@router.get("/ingredients/{ingredient_id}")
def get_ingredient(ingredient_id: int, db: Session = Depends(get_db)):
    ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu")
    return ing


@router.post("/ingredients")
def create_ingredient(data: IngredientCreate, db: Session = Depends(get_db)):
    existing = db.query(Ingredient).filter(Ingredient.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Nguyên liệu '{data.name}' đã tồn tại")
    ing = Ingredient(**data.dict())
    db.add(ing)
    db.commit()
    db.refresh(ing)
    return ing


@router.put("/ingredients/{ingredient_id}")
def update_ingredient(ingredient_id: int, data: IngredientUpdate, db: Session = Depends(get_db)):
    ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu")
    for field, value in data.dict(exclude_none=True).items():
        setattr(ing, field, value)
    db.commit()
    db.refresh(ing)
    return ing


@router.delete("/ingredients/{ingredient_id}")
def delete_ingredient(ingredient_id: int, db: Session = Depends(get_db)):
    ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu")
    db.delete(ing)
    db.commit()
    return {"message": f"Đã xóa nguyên liệu '{ing.name}'"}


# ─── Nhập Kho Thủ Công ───────────────────────────────────────────────────────

@router.post("/ingredients/{ingredient_id}/stock-in")
def stock_in(ingredient_id: int, data: StockInRequest, db: Session = Depends(get_db)):
    ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu")
    if data.quantity <= 0:
        raise HTTPException(status_code=400, detail="Số lượng nhập phải lớn hơn 0")

    qty_before = ing.quantity
    ing.quantity += data.quantity
    qty_after = ing.quantity

    tx = InventoryTransaction(
        ingredient_id=ing.id,
        transaction_type=InventoryTransactionType.stock_in,
        quantity_change=data.quantity,
        quantity_before=qty_before,
        quantity_after=qty_after,
        reason=data.reason or "Nhập kho thủ công",
        performed_by=data.performed_by or "Warehouse Manager"
    )
    db.add(tx)

    # Cập nhật lại tất cả món có dùng nguyên liệu này
    for link in ing.menu_links:
        _refresh_menu_item_availability(link.menu_item_id, db)

    db.commit()
    return {
        "message": f"Đã nhập {data.quantity} {ing.unit} nguyên liệu '{ing.name}'",
        "quantity_before": qty_before,
        "quantity_after": qty_after,
    }


@router.post("/ingredients/{ingredient_id}/adjust")
def adjust_stock(ingredient_id: int, data: AdjustRequest, db: Session = Depends(get_db)):
    """Điều chỉnh tồn kho (kiểm kê)"""
    ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu")

    qty_before = ing.quantity
    ing.quantity = data.new_quantity
    qty_after = ing.quantity

    tx = InventoryTransaction(
        ingredient_id=ing.id,
        transaction_type=InventoryTransactionType.adjust,
        quantity_change=qty_after - qty_before,
        quantity_before=qty_before,
        quantity_after=qty_after,
        reason=data.reason or "Điều chỉnh kiểm kê",
        performed_by=data.performed_by or "Warehouse Manager"
    )
    db.add(tx)

    for link in ing.menu_links:
        _refresh_menu_item_availability(link.menu_item_id, db)

    db.commit()
    return {
        "message": f"Đã điều chỉnh tồn kho '{ing.name}': {qty_before} → {qty_after} {ing.unit}",
        "quantity_before": qty_before,
        "quantity_after": qty_after,
    }


# ─── Lịch Sử Giao Dịch ──────────────────────────────────────────────────────

@router.get("/transactions")
def get_transactions(
    ingredient_id: Optional[int] = None,
    transaction_type: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    q = db.query(InventoryTransaction).join(Ingredient)
    if ingredient_id:
        q = q.filter(InventoryTransaction.ingredient_id == ingredient_id)
    if transaction_type:
        q = q.filter(InventoryTransaction.transaction_type == transaction_type)
    txs = q.order_by(InventoryTransaction.created_at.desc()).limit(limit).all()
    return [{
        "id": t.id,
        "ingredient_id": t.ingredient_id,
        "ingredient_name": t.ingredient.name,
        "ingredient_unit": t.ingredient.unit,
        "transaction_type": t.transaction_type,
        "quantity_change": t.quantity_change,
        "quantity_before": t.quantity_before,
        "quantity_after": t.quantity_after,
        "reason": t.reason,
        "order_id": t.order_id,
        "performed_by": t.performed_by,
        "created_at": t.created_at,
    } for t in txs]


# ─── Công Thức Món Ăn (MenuItemIngredient) ──────────────────────────────────

@router.get("/menu-ingredients")
def get_menu_ingredients(menu_item_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(MenuItemIngredient)
    if menu_item_id:
        q = q.filter(MenuItemIngredient.menu_item_id == menu_item_id)
    links = q.all()
    return [{
        "id": lk.id,
        "menu_item_id": lk.menu_item_id,
        "menu_item_name": lk.menu_item.name if lk.menu_item else None,
        "ingredient_id": lk.ingredient_id,
        "ingredient_name": lk.ingredient.name if lk.ingredient else None,
        "ingredient_unit": lk.ingredient.unit if lk.ingredient else None,
        "quantity_needed": lk.quantity_needed,
    } for lk in links]


@router.post("/menu-ingredients")
def add_menu_ingredient(data: MenuIngredientCreate, db: Session = Depends(get_db)):
    existing = db.query(MenuItemIngredient).filter(
        MenuItemIngredient.menu_item_id == data.menu_item_id,
        MenuItemIngredient.ingredient_id == data.ingredient_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Liên kết này đã tồn tại")

    link = MenuItemIngredient(**data.dict())
    db.add(link)
    db.commit()
    db.refresh(link)

    _refresh_menu_item_availability(data.menu_item_id, db)
    db.commit()
    return {"id": link.id, "message": "Đã thêm nguyên liệu vào công thức"}


@router.put("/menu-ingredients/{link_id}")
def update_menu_ingredient(link_id: int, data: MenuIngredientUpdate, db: Session = Depends(get_db)):
    link = db.query(MenuItemIngredient).filter(MenuItemIngredient.id == link_id).first()
    if not link:
        raise HTTPException(status_code=404, detail="Không tìm thấy liên kết")
    link.quantity_needed = data.quantity_needed
    db.commit()
    _refresh_menu_item_availability(link.menu_item_id, db)
    db.commit()
    return {"message": "Đã cập nhật định mức"}


@router.delete("/menu-ingredients/{link_id}")
def delete_menu_ingredient(link_id: int, db: Session = Depends(get_db)):
    link = db.query(MenuItemIngredient).filter(MenuItemIngredient.id == link_id).first()
    if not link:
        raise HTTPException(status_code=404, detail="Không tìm thấy liên kết")
    menu_item_id = link.menu_item_id
    db.delete(link)
    db.commit()
    _refresh_menu_item_availability(menu_item_id, db)
    db.commit()
    return {"message": "Đã xóa nguyên liệu khỏi công thức"}


# ─── Thống Kê Kho ────────────────────────────────────────────────────────────

@router.get("/stats")
def get_inventory_stats(db: Session = Depends(get_db)):
    all_ing = db.query(Ingredient).filter(Ingredient.is_active == True).all()
    total = len(all_ing)
    low_stock = sum(1 for i in all_ing if i.quantity <= i.low_stock_threshold)
    out_of_stock = sum(1 for i in all_ing if i.quantity <= 0)
    total_tx = db.query(InventoryTransaction).count()
    return {
        "total_ingredients": total,
        "low_stock_count": low_stock,
        "out_of_stock_count": out_of_stock,
        "total_transactions": total_tx,
    }


# ─── Cleanup Lịch Sử Giao Dịch ───────────────────────────────────────────────

from pydantic import BaseModel as _BM2

class TxCleanupRequest(_BM2):
    older_than_days: int = 90   # Xóa giao dịch cũ hơn N ngày

@router.post("/transactions/cleanup")
def cleanup_transactions(data: TxCleanupRequest, db: Session = Depends(get_db)):
    """Xóa lịch sử giao dịch kho cũ hơn N ngày để dọn database."""
    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(days=data.older_than_days)
    txs = db.query(InventoryTransaction).filter(
        InventoryTransaction.created_at < cutoff
    ).all()
    count = len(txs)
    for tx in txs:
        db.delete(tx)
    db.commit()
    return {"deleted": count, "message": f"Đã xóa {count} giao dịch cũ hơn {data.older_than_days} ngày"}

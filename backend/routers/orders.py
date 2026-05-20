from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from models import Order, OrderItem, MenuItem, Table, TableStatus, OrderStatus, Payment, PaymentMethod, get_db
from schemas import OrderCreate, OrderStatusUpdate, OrderOut, PaymentCreate, PaymentOut

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderOut)
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    # Validate items
    if not data.items:
        raise HTTPException(status_code=400, detail="Đơn hàng phải có ít nhất 1 món")

    total = 0.0
    order_items = []
    for item_data in data.items:
        menu_item = db.query(MenuItem).filter(
            MenuItem.id == item_data.menu_item_id,
            MenuItem.is_available == True
        ).first()
        if not menu_item:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy món ID {item_data.menu_item_id}")
        subtotal = menu_item.price * item_data.quantity
        total += subtotal
        order_items.append(OrderItem(
            menu_item_id=item_data.menu_item_id,
            quantity=item_data.quantity,
            price=menu_item.price,
            note=item_data.note
        ))

    order = Order(
        table_id=data.table_id,
        customer_name=data.customer_name,
        customer_phone=data.customer_phone,
        note=data.note,
        total=total,
        items=order_items
    )
    db.add(order)

    # Update table status if table_id is given
    if data.table_id:
        table = db.query(Table).filter(Table.id == data.table_id).first()
        if table:
            table.status = TableStatus.occupied

    db.commit()
    db.refresh(order)

    # Tự động xuất kho ngay lập tức đối với đơn hàng online
    is_online = not data.table_id or (data.note and '[Online/Giao hàng]' in data.note)
    if is_online:
        try:
            from routers.inventory import deduct_inventory_for_order
            deduct_inventory_for_order(order.id, order.items, db)
            db.commit()
        except Exception as e:
            import logging
            logging.warning(f"[Inventory] Không thể xuất kho cho đơn online #{order.id}: {e}")

    return order


@router.get("", response_model=List[OrderOut])
def get_orders(
    status: Optional[str] = None,
    table_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    q = db.query(Order)
    if status:
        q = q.filter(Order.status == status)
    if table_id:
        q = q.filter(Order.table_id == table_id)
    return q.order_by(Order.created_at.desc()).all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    return order


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(order_id: int, data: OrderStatusUpdate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")

    old_status = order.status  # Lưu trạng thái cũ để kiểm tra duplicate

    # Lưu lại thông tin cần dùng TRƯỚC khi commit (tránh stale object)
    order_customer_phone = (data.customer_phone or "").strip() or order.customer_phone
    order_total = order.total

    # Nếu được cung cấp SĐT, lưu vào đơn hàng nếu chưa có
    if data.customer_phone and not order.customer_phone:
        order.customer_phone = data.customer_phone.strip()

    order.status = data.status
    order.updated_at = datetime.utcnow()

    # If order is paid/cancelled, free the table
    if data.status in [OrderStatus.paid, OrderStatus.cancelled]:
        if order.table_id:
            table = db.query(Table).filter(Table.id == order.table_id).first()
            if table:
                # Check if there are other active orders on this table
                other_active = db.query(Order).filter(
                    Order.table_id == order.table_id,
                    Order.id != order_id,
                    Order.status.notin_([OrderStatus.paid, OrderStatus.cancelled])
                ).first()
                if not other_active:
                    table.status = TableStatus.available

    db.commit()
    db.refresh(order)

    # Tự động xuất kho khi admin xác nhận đơn (chỉ dành cho đơn tại chỗ, đơn online đã xuất kho khi tạo)
    if data.status == OrderStatus.confirmed and old_status != OrderStatus.confirmed:
        is_online = not order.table_id or (order.note and '[Online/Giao hàng]' in order.note)
        if not is_online:
            try:
                from routers.inventory import deduct_inventory_for_order
                deduct_inventory_for_order(order.id, order.items, db)
                db.commit()
            except Exception as e:
                import logging
                logging.warning(f"[Inventory] Không thể xuất kho cho đơn #{order.id}: {e}")

    # Cộng điểm loyalty khi admin xác nhận thanh toán
    # Chỉ cộng khi trạng thái vừa chuyển sang paid (tránh cộng lại nếu bấm nhiều lần)
    # Dùng thông tin đã lưu trước để tránh stale object sau commit
    if data.status == OrderStatus.paid and old_status != OrderStatus.paid:
        try:
            from routers.loyalty import award_points_for_order
            if order_customer_phone:
                award_points_for_order(order_id, order_customer_phone, order_total, db)
        except Exception as e:
            import logging
            logging.warning(f"[Loyalty] Không thể cộng điểm cho đơn #{order_id}: {e}")

    return order


@router.post("/payment", response_model=PaymentOut)
def create_payment(data: PaymentCreate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == data.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    if order.payment:
        raise HTTPException(status_code=400, detail="Đơn hàng đã thanh toán")

    # Lưu lại thông tin cần dùng TRƯỚC khi commit (tránh stale object)
    order_id = order.id
    order_total = order.total
    # Ưu tiên: SĐT từ request (nhập tại quầy) > SĐT từ order (đặt qua app)
    customer_phone = (data.customer_phone or "").strip() or order.customer_phone

    # Nếu staff cung cấp SĐT tại quầy, cập nhật vào order để lưu lại
    if data.customer_phone and not order.customer_phone:
        order.customer_phone = data.customer_phone.strip()

    payment = Payment(order_id=data.order_id, method=data.method, amount=order.total)
    order.status = OrderStatus.paid
    order.updated_at = datetime.utcnow()

    # Free the table
    if order.table_id:
        table = db.query(Table).filter(Table.id == order.table_id).first()
        if table:
            other_active = db.query(Order).filter(
                Order.table_id == order.table_id,
                Order.id != data.order_id,
                Order.status.notin_([OrderStatus.paid, OrderStatus.cancelled])
            ).first()
            if not other_active:
                table.status = TableStatus.available

    db.add(payment)
    db.commit()
    db.refresh(payment)

    # Tích điểm loyalty — dùng SĐT đã xác định ở trên
    try:
        from routers.loyalty import award_points_for_order
        if customer_phone:
            award_points_for_order(order_id, customer_phone, order_total, db)
    except Exception as e:
        import logging
        logging.warning(f"[Loyalty] Không thể cộng điểm cho đơn #{order_id} (method: {data.method}): {e}")

    return payment


# ─── Bulk Cleanup ─────────────────────────────────────────────────────────────

from pydantic import BaseModel as _BM
from typing import List as _List

class CleanupRequest(_BM):
    statuses: _List[str] = ["paid", "cancelled"]

@router.post("/cleanup")
def cleanup_orders(data: CleanupRequest, db: Session = Depends(get_db)):
    """Xóa hàng loạt đơn hàng đã hoàn tất (paid / cancelled / served).
    Lịch sử giao dịch kho vẫn được giữ nguyên."""
    allowed = {"paid", "cancelled", "served"}
    target = [s for s in data.statuses if s in allowed]
    if not target:
        raise HTTPException(status_code=400, detail="Chỉ có thể xóa đơn ở trạng thái: paid, cancelled, served")

    orders_to_delete = db.query(Order).filter(Order.status.in_(target)).all()
    count = len(orders_to_delete)
    for order in orders_to_delete:
        if order.payment:
            db.delete(order.payment)
        db.delete(order)
    db.commit()
    return {"deleted": count, "message": f"Đã xóa {count} đơn hàng ({', '.join(target)})"}

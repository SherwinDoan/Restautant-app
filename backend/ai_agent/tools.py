"""
AI Agent Tools — các hàm (tools) để AI Agent sử dụng
Mỗi tool là một Python function kết nối với database để thực hiện nghiệp vụ
"""
from sqlalchemy.orm import Session
from models import MenuItem, Category, Table, TableStatus, Reservation, ReservationStatus, Order, OrderItem, OrderStatus, CustomerLoyalty, LoyaltyReward, LoyaltyConfig, LoyaltyTransaction
from datetime import datetime


def get_menu(db: Session, category_name: str = None, max_price: float = None, tag: str = None) -> dict:
    """Lấy thực đơn, có thể lọc theo danh mục, giá, hoặc tag"""
    q = db.query(MenuItem).filter(MenuItem.is_available == True)

    if category_name:
        q = q.join(Category).filter(Category.name.ilike(f"%{category_name}%"))
    if max_price:
        q = q.filter(MenuItem.price <= max_price)
    if tag:
        q = q.filter(MenuItem.tags.ilike(f"%{tag}%"))

    items = q.all()
    if not items:
        return {"success": False, "message": "Không tìm thấy món ăn phù hợp"}

    result = []
    for item in items:
        result.append({
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "price": item.price,
            "category": item.category.name if item.category else "",
            "tags": item.tags or ""
        })
    return {"success": True, "items": result, "total": len(result)}


def recommend_dishes(db: Session, preference: str = None, exclude_tags: str = None, budget: float = None) -> dict:
    """
    Gợi ý món ăn phù hợp với sở thích, loại trừ dị ứng, và ngân sách
    preference: 'spicy', 'vegetarian', 'seafood', 'beef', 'chicken'...
    exclude_tags: 'seafood', 'pork', 'spicy'...
    budget: số tiền tối đa
    """
    q = db.query(MenuItem).filter(MenuItem.is_available == True)

    if preference:
        q = q.filter(MenuItem.tags.ilike(f"%{preference}%") | MenuItem.name.ilike(f"%{preference}%") | MenuItem.description.ilike(f"%{preference}%"))
    if exclude_tags:
        for tag in exclude_tags.split(","):
            tag = tag.strip()
            q = q.filter(~MenuItem.tags.ilike(f"%{tag}%"))
    if budget:
        q = q.filter(MenuItem.price <= budget)

    items = q.limit(5).all()
    if not items:
        return {"success": False, "message": "Không tìm thấy món phù hợp với yêu cầu của bạn"}

    result = [{"id": i.id, "name": i.name, "description": i.description, "price": i.price, "tags": i.tags or ""} for i in items]
    return {"success": True, "recommendations": result}


def check_table_availability(db: Session, guests: int = 1) -> dict:
    """Kiểm tra bàn trống cho số lượng khách"""
    available = db.query(Table).filter(
        Table.status == TableStatus.available,
        Table.capacity >= guests
    ).order_by(Table.capacity).all()

    if not available:
        return {"success": False, "message": f"Hiện không có bàn trống phù hợp cho {guests} người"}

    tables = [{"id": t.id, "number": t.number, "capacity": t.capacity, "location": t.location} for t in available]
    return {"success": True, "available_tables": tables, "count": len(tables)}


def create_reservation(db: Session, customer_name: str, customer_phone: str,
                       guests: int, date: str, time: str, note: str = None) -> dict:
    """Tạo đặt bàn mới"""
    # Find suitable table
    table = db.query(Table).filter(
        Table.status == TableStatus.available,
        Table.capacity >= guests
    ).order_by(Table.capacity).first()

    reservation = Reservation(
        table_id=table.id if table else None,
        customer_name=customer_name,
        customer_phone=customer_phone,
        guests=guests,
        date=date,
        time=time,
        note=note,
        status=ReservationStatus.pending   # ← explicit để admin filter thấy ngay
    )
    db.add(reservation)

    if table:
        table.status = TableStatus.reserved

    db.commit()
    db.refresh(reservation)

    return {
        "success": True,
        "reservation_id": reservation.id,
        "table_number": table.number if table else "Sẽ được phân công",
        "message": f"Đặt bàn thành công! Mã đặt bàn: #{reservation.id}. Bàn số {table.number if table else 'chờ phân công'} cho {guests} người vào {time} ngày {date}."
    }


def get_order_status(db: Session, order_id: int) -> dict:
    """Tra cứu trạng thái đơn hàng"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return {"success": False, "message": f"Không tìm thấy đơn hàng #{order_id}"}

    status_map = {
        "pending": "⏳ Chờ xác nhận",
        "confirmed": "✅ Đã xác nhận",
        "preparing": "👨‍🍳 Đang chế biến",
        "served": "🍽️ Đã phục vụ",
        "paid": "💰 Đã thanh toán",
        "cancelled": "❌ Đã hủy"
    }

    items = [
        f"{oi.menu_item.name} x{oi.quantity} ({oi.price * oi.quantity:,.0f}đ)"
        for oi in order.items
    ]

    return {
        "success": True,
        "order_id": order.id,
        "status": status_map.get(order.status, order.status),
        "total": f"{order.total:,.0f}đ",
        "items": items,
        "created_at": order.created_at.strftime("%H:%M %d/%m/%Y"),
        "table": f"Bàn {order.table_id}" if order.table_id else "Mang về"
    }


def create_order(db: Session, table_id: int, items: list, customer_name: str = None, note: str = None) -> dict:
    """
    Tạo đơn gọi món
    items: list of {"menu_item_id": int, "quantity": int}
    """
    if not items:
        return {"success": False, "message": "Vui lòng chọn ít nhất 1 món"}

    total = 0.0
    order_items = []
    item_names = []

    for item_data in items:
        menu_item = db.query(MenuItem).filter(
            MenuItem.id == item_data["menu_item_id"],
            MenuItem.is_available == True
        ).first()
        if not menu_item:
            return {"success": False, "message": f"Không tìm thấy món ID {item_data['menu_item_id']}"}
        subtotal = menu_item.price * item_data["quantity"]
        total += subtotal
        item_names.append(f"{menu_item.name} x{item_data['quantity']}")
        order_items.append(OrderItem(
            menu_item_id=item_data["menu_item_id"],
            quantity=item_data["quantity"],
            price=menu_item.price
        ))

    order = Order(
        table_id=table_id,
        customer_name=customer_name,
        note=note,
        total=total,
        items=order_items
    )
    db.add(order)

    # Update table status
    if table_id:
        table = db.query(Table).filter(Table.id == table_id).first()
        if table:
            table.status = TableStatus.occupied

    db.commit()
    db.refresh(order)

    return {
        "success": True,
        "order_id": order.id,
        "items": item_names,
        "total": f"{total:,.0f}đ",
        "message": f"Đặt món thành công! Mã đơn hàng #{order.id}. Tổng tiền: {total:,.0f}đ. Bếp sẽ chuẩn bị ngay!"
    }


def get_loyalty_info(db: Session, phone: str) -> dict:
    """Tra cứu thông tin thẻ thành viên (điểm, hạng, lịch sử) theo số điện thoại"""
    loyalty = db.query(CustomerLoyalty).filter(CustomerLoyalty.phone == phone).first()
    if not loyalty:
        return {
            "success": False,
            "message": f"Không tìm thấy thẻ thành viên với số điện thoại {phone}. Bạn có thể đăng ký tài khoản để bắt đầu tích điểm!"
        }

    tier_labels = {
        "bronze": "🥉 Đồng",
        "silver": "🥈 Bạc",
        "gold":   "🥇 Vàng",
        "vip":    "💎 VIP"
    }
    tier_next = {
        "bronze": ("silver", 500),
        "silver": ("gold",   2000),
        "gold":   ("vip",    5000),
        "vip":    (None,     None)
    }

    current_tier = loyalty.tier
    tier_display = tier_labels.get(current_tier, current_tier)
    next_info = tier_next.get(current_tier, (None, None))

    # Recent 5 transactions
    recent_txns = db.query(LoyaltyTransaction).filter(
        LoyaltyTransaction.loyalty_id == loyalty.id
    ).order_by(LoyaltyTransaction.created_at.desc()).limit(5).all()

    txn_list = []
    for t in recent_txns:
        sign = "+" if t.points > 0 else ""
        txn_list.append({
            "type": t.type,
            "points": f"{sign}{t.points}",
            "description": t.description or "",
            "date": t.created_at.strftime("%d/%m/%Y")
        })

    result = {
        "success": True,
        "customer_name": loyalty.customer.full_name if loyalty.customer else "Khách hàng",
        "phone": loyalty.phone,
        "points_balance": loyalty.points_balance,
        "lifetime_points": loyalty.lifetime_points,
        "points_redeemed": loyalty.points_redeemed,
        "tier": tier_display,
        "joined_at": loyalty.joined_at.strftime("%d/%m/%Y"),
        "recent_transactions": txn_list
    }

    if next_info[0]:
        next_tier_label = tier_labels.get(next_info[0], next_info[0])
        points_needed = next_info[1] - loyalty.lifetime_points
        if points_needed > 0:
            result["next_tier"] = f"Cần thêm {points_needed} điểm để lên hạng {next_tier_label}"
        else:
            result["next_tier"] = f"Đã đủ điều kiện lên hạng {next_tier_label}!"
    else:
        result["next_tier"] = "Bạn đang ở hạng cao nhất — VIP 💎!"

    return result


def get_loyalty_rewards(db: Session, tier: str = None) -> dict:
    """Xem danh sách phần thưởng có thể đổi điểm, có thể lọc theo hạng"""
    q = db.query(LoyaltyReward).filter(LoyaltyReward.is_active == True)
    rewards = q.order_by(LoyaltyReward.points_required).all()

    if not rewards:
        return {"success": False, "message": "Hiện chưa có phần thưởng nào khả dụng."}

    tier_order = {"bronze": 1, "silver": 2, "gold": 3, "vip": 4}
    filter_level = tier_order.get(tier, 0) if tier else 0

    result = []
    for r in rewards:
        min_level = tier_order.get(r.min_tier, 1)
        if filter_level and min_level > filter_level:
            continue
        stock_label = "Không giới hạn" if r.stock == -1 else f"Còn {r.stock}"
        result.append({
            "id": r.id,
            "name": f"{r.image_url or ''} {r.name}".strip(),
            "description": r.description or "",
            "points_required": r.points_required,
            "reward_type": r.reward_type,
            "reward_value": r.reward_value,
            "min_tier": r.min_tier,
            "stock": stock_label
        })

    if not result:
        return {"success": False, "message": "Không có phần thưởng phù hợp với hạng của bạn."}

    return {"success": True, "rewards": result, "total": len(result)}

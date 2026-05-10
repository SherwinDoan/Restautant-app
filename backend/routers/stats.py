from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date
from models import Order, OrderStatus, Table, TableStatus, Reservation, ReservationStatus, Payment, get_db
from schemas import StatsSummary

router = APIRouter(prefix="/stats", tags=["statistics"])


@router.get("/summary", response_model=StatsSummary)
def get_stats_summary(db: Session = Depends(get_db)):
    today = date.today().isoformat()
    month_start = date.today().replace(day=1).isoformat()

    # Today's orders
    orders_today = db.query(Order).filter(
        func.date(Order.created_at) == today
    ).all()
    revenue_today = sum(o.total for o in orders_today if o.status == OrderStatus.paid)

    # Month's orders
    orders_month = db.query(Order).filter(
        func.date(Order.created_at) >= month_start
    ).all()
    revenue_month = sum(o.total for o in orders_month if o.status == OrderStatus.paid)

    # Tables
    available_tables = db.query(Table).filter(Table.status == TableStatus.available).count()
    occupied_tables = db.query(Table).filter(Table.status == TableStatus.occupied).count()

    # Pending
    pending_orders = db.query(Order).filter(
        Order.status.in_([OrderStatus.pending, OrderStatus.confirmed, OrderStatus.preparing])
    ).count()
    pending_reservations = db.query(Reservation).filter(
        Reservation.status == ReservationStatus.pending
    ).count()

    return StatsSummary(
        total_orders_today=len(orders_today),
        revenue_today=revenue_today,
        total_orders_month=len(orders_month),
        revenue_month=revenue_month,
        available_tables=available_tables,
        occupied_tables=occupied_tables,
        pending_orders=pending_orders,
        pending_reservations=pending_reservations
    )


@router.get("/revenue")
def get_revenue_chart(db: Session = Depends(get_db)):
    """Revenue for last 7 days"""
    from datetime import timedelta
    result = []
    for i in range(6, -1, -1):
        day = (date.today() - timedelta(days=i)).isoformat()
        orders = db.query(Order).filter(
            func.date(Order.created_at) == day,
            Order.status == OrderStatus.paid
        ).all()
        result.append({
            "date": day,
            "revenue": sum(o.total for o in orders),
            "orders": len(orders)
        })
    return result


@router.get("/popular-items")
def get_popular_items(db: Session = Depends(get_db)):
    """Top 10 best-selling items"""
    from models import OrderItem, MenuItem
    from sqlalchemy import desc
    items = db.query(
        MenuItem.name,
        MenuItem.price,
        func.sum(OrderItem.quantity).label("total_sold"),
        func.sum(OrderItem.quantity * OrderItem.price).label("total_revenue")
    ).join(OrderItem, MenuItem.id == OrderItem.menu_item_id)\
     .group_by(MenuItem.id)\
     .order_by(desc("total_sold"))\
     .limit(10).all()

    return [
        {
            "name": item.name,
            "price": item.price,
            "total_sold": item.total_sold,
            "total_revenue": item.total_revenue
        }
        for item in items
    ]


@router.get("/payment-breakdown")
def get_payment_breakdown(db: Session = Depends(get_db)):
    """Revenue breakdown by payment method — today and this month"""
    today = date.today().isoformat()
    month_start = date.today().replace(day=1).isoformat()

    from models import PaymentMethod
    methods = [PaymentMethod.cash, PaymentMethod.card, PaymentMethod.transfer]
    method_labels = {PaymentMethod.cash: "cash", PaymentMethod.card: "card", PaymentMethod.transfer: "transfer"}

    result = []
    for method in methods:
        payments_today = db.query(Payment).join(Order, Payment.order_id == Order.id).filter(
            Payment.method == method,
            func.date(Order.created_at) == today
        ).all()
        payments_month = db.query(Payment).join(Order, Payment.order_id == Order.id).filter(
            Payment.method == method,
            func.date(Order.created_at) >= month_start
        ).all()
        result.append({
            "method": method_labels[method],
            "today_count": len(payments_today),
            "today_revenue": sum(p.amount for p in payments_today),
            "month_count": len(payments_month),
            "month_revenue": sum(p.amount for p in payments_month),
        })
    return result

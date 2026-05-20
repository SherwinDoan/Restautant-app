from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from models import TableStatus, OrderStatus, ReservationStatus, PaymentMethod


# ─── Category ───────────────────────────────────────────────────────
class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None

class CategoryCreate(CategoryBase):
    pass

class CategoryOut(CategoryBase):
    id: int
    class Config:
        from_attributes = True


# ─── MenuItem ───────────────────────────────────────────────────────
class MenuItemBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    image_url: Optional[str] = None
    is_available: bool = True
    tags: Optional[str] = None
    category_id: int

class MenuItemCreate(MenuItemBase):
    pass

class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    image_url: Optional[str] = None
    is_available: Optional[bool] = None
    tags: Optional[str] = None
    category_id: Optional[int] = None

class MenuItemOut(MenuItemBase):
    id: int
    category: Optional[CategoryOut] = None
    class Config:
        from_attributes = True


# ─── Table ──────────────────────────────────────────────────────────
class TableBase(BaseModel):
    number: int
    capacity: int
    location: Optional[str] = None

class TableCreate(TableBase):
    pass

class TableStatusUpdate(BaseModel):
    status: TableStatus

class TableUpdate(BaseModel):
    number: Optional[int] = None
    capacity: Optional[int] = None
    location: Optional[str] = None

class TableOut(TableBase):
    id: int
    status: TableStatus
    class Config:
        from_attributes = True


# ─── Reservation ────────────────────────────────────────────────────
class ReservationCreate(BaseModel):
    customer_name: str
    customer_phone: str
    customer_email: Optional[str] = None
    guests: int
    date: str
    time: str
    note: Optional[str] = None

class ReservationStatusUpdate(BaseModel):
    status: ReservationStatus

class ReservationOut(ReservationCreate):
    id: int
    table_id: Optional[int] = None
    status: ReservationStatus
    created_at: datetime
    class Config:
        from_attributes = True


# ─── Order ──────────────────────────────────────────────────────────
class OrderItemCreate(BaseModel):
    menu_item_id: int
    quantity: int
    note: Optional[str] = None

class OrderCreate(BaseModel):
    table_id: Optional[int] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    note: Optional[str] = None
    items: List[OrderItemCreate]

class OrderStatusUpdate(BaseModel):
    status: OrderStatus
    customer_phone: Optional[str] = None

class OrderItemOut(BaseModel):
    id: int
    menu_item_id: int
    quantity: int
    price: float
    note: Optional[str] = None
    menu_item: Optional[MenuItemOut] = None
    class Config:
        from_attributes = True

class OrderOut(BaseModel):
    id: int
    table_id: Optional[int] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    status: OrderStatus
    total: float
    note: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemOut] = []
    payment: Optional['PaymentOut'] = None
    class Config:
        from_attributes = True


# ─── Payment ────────────────────────────────────────────────────────
class PaymentCreate(BaseModel):
    order_id: int
    method: PaymentMethod
    customer_phone: Optional[str] = None  # SĐT để tích điểm loyalty (tùy chọn)

class PaymentOut(BaseModel):
    id: int
    order_id: int
    method: PaymentMethod
    amount: float
    paid_at: datetime
    class Config:
        from_attributes = True


# ─── Auth ───────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ─── AI Chat ────────────────────────────────────────────────────────
class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = "default"


# ─── Stats ──────────────────────────────────────────────────────────
class StatsSummary(BaseModel):
    total_orders_today: int
    revenue_today: float
    total_orders_month: int
    revenue_month: float
    available_tables: int
    occupied_tables: int
    pending_orders: int
    pending_reservations: int

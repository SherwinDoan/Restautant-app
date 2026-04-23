from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import enum

SQLALCHEMY_DATABASE_URL = "sqlite:///./restaurant.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class TableStatus(str, enum.Enum):
    available = "available"
    occupied = "occupied"
    reserved = "reserved"


class OrderStatus(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    preparing = "preparing"
    served = "served"
    paid = "paid"
    cancelled = "cancelled"


class ReservationStatus(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    cancelled = "cancelled"
    completed = "completed"


class PaymentMethod(str, enum.Enum):
    cash = "cash"
    card = "card"
    transfer = "transfer"


class Customer(Base):
    """Tài khoản khách hàng — đăng ký/đăng nhập riêng biệt với admin"""
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(200), nullable=False)
    phone = Column(String(20), nullable=False, unique=True, index=True)
    email = Column(String(200), nullable=True, unique=True, index=True)
    hashed_password = Column(String(200), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)




class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    items = relationship("MenuItem", back_populates="category")


class MenuItem(Base):
    __tablename__ = "menu_items"
    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    image_url = Column(String(500), nullable=True)
    is_available = Column(Boolean, default=True)
    tags = Column(String(500), nullable=True)  # comma-separated: "spicy,vegetarian,bestseller"
    category = relationship("Category", back_populates="items")
    order_items = relationship("OrderItem", back_populates="menu_item")


class Table(Base):
    __tablename__ = "tables"
    id = Column(Integer, primary_key=True, index=True)
    number = Column(Integer, nullable=False, unique=True)
    capacity = Column(Integer, nullable=False)
    status = Column(Enum(TableStatus), default=TableStatus.available)
    location = Column(String(100), nullable=True)  # "indoor", "outdoor", "vip"
    orders = relationship("Order", back_populates="table")
    reservations = relationship("Reservation", back_populates="table")


class Reservation(Base):
    __tablename__ = "reservations"
    id = Column(Integer, primary_key=True, index=True)
    table_id = Column(Integer, ForeignKey("tables.id"), nullable=True)
    customer_name = Column(String(200), nullable=False)
    customer_phone = Column(String(20), nullable=False)
    customer_email = Column(String(200), nullable=True)
    guests = Column(Integer, nullable=False)
    date = Column(String(20), nullable=False)  # YYYY-MM-DD
    time = Column(String(10), nullable=False)  # HH:MM
    status = Column(Enum(ReservationStatus), default=ReservationStatus.pending)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    table = relationship("Table", back_populates="reservations")


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    table_id = Column(Integer, ForeignKey("tables.id"), nullable=True)
    customer_name = Column(String(200), nullable=True)
    customer_phone = Column(String(20), nullable=True)
    status = Column(Enum(OrderStatus), default=OrderStatus.pending)
    note = Column(Text, nullable=True)
    total = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    table = relationship("Table", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    payment = relationship("Payment", back_populates="order", uselist=False)


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    price = Column(Float, nullable=False)
    note = Column(String(500), nullable=True)
    order = relationship("Order", back_populates="items")
    menu_item = relationship("MenuItem", back_populates="order_items")


class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, unique=True)
    method = Column(Enum(PaymentMethod), nullable=False)
    amount = Column(Float, nullable=False)
    paid_at = Column(DateTime, default=datetime.utcnow)
    order = relationship("Order", back_populates="payment")


# ─── Loyalty Program ────────────────────────────────────────────────────────

class LoyaltyConfig(Base):
    """Cấu hình chương trình tích điểm (singleton - chỉ 1 dòng)"""
    __tablename__ = "loyalty_config"
    id = Column(Integer, primary_key=True, default=1)
    spend_per_point = Column(Float, default=10000.0)   # VNĐ cần chi để được 1 điểm
    bronze_threshold = Column(Integer, default=0)       # Hạng Bronze: 0+ điểm
    silver_threshold = Column(Integer, default=500)     # Hạng Silver: 500+ điểm
    gold_threshold = Column(Integer, default=2000)      # Hạng Gold:   2000+ điểm
    vip_threshold = Column(Integer, default=5000)       # Hạng VIP:    5000+ điểm
    birthday_bonus_points = Column(Integer, default=100)  # Điểm tặng sinh nhật
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LoyaltyReward(Base):
    """Phần thưởng có thể đổi bằng điểm"""
    __tablename__ = "loyalty_rewards"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    image_url = Column(String(10), nullable=True)       # emoji
    points_required = Column(Integer, nullable=False)   # Điểm cần để đổi
    reward_type = Column(String(50), default="voucher") # "voucher" | "free_item" | "discount"
    reward_value = Column(Float, default=0.0)           # Giá trị voucher hoặc % giảm giá
    min_tier = Column(String(20), default="bronze")     # Hạng tối thiểu để đổi
    is_active = Column(Boolean, default=True)
    stock = Column(Integer, default=-1)                 # -1 = không giới hạn
    created_at = Column(DateTime, default=datetime.utcnow)


class CustomerLoyalty(Base):
    """Thông tin loyalty của từng khách hàng"""
    __tablename__ = "customer_loyalty"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, unique=True)
    phone = Column(String(20), nullable=False, index=True)  # Denormalized để lookup nhanh
    points_balance = Column(Integer, default=0)         # Điểm hiện có
    lifetime_points = Column(Integer, default=0)        # Tổng điểm đã tích (không trừ)
    points_redeemed = Column(Integer, default=0)        # Tổng điểm đã đổi
    tier = Column(String(20), default="bronze")         # bronze / silver / gold / vip
    birthday = Column(String(10), nullable=True)        # MM-DD (không lưu năm)
    birthday_bonus_given_year = Column(Integer, nullable=True)  # Tránh tặng 2 lần/năm
    joined_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    customer = relationship("Customer")
    transactions = relationship("LoyaltyTransaction", back_populates="loyalty", order_by="LoyaltyTransaction.created_at.desc()")


class LoyaltyTransaction(Base):
    """Lịch sử tích/đổi điểm"""
    __tablename__ = "loyalty_transactions"
    id = Column(Integer, primary_key=True, index=True)
    loyalty_id = Column(Integer, ForeignKey("customer_loyalty.id"), nullable=False)
    type = Column(String(20), nullable=False)           # "earn" | "redeem" | "bonus" | "expire"
    points = Column(Integer, nullable=False)            # Dương = tích, Âm = đổi/trừ
    description = Column(String(500), nullable=True)    # Mô tả giao dịch
    order_id = Column(Integer, nullable=True)           # Liên kết đơn hàng nếu có
    reward_id = Column(Integer, nullable=True)          # Liên kết phần thưởng nếu có
    created_at = Column(DateTime, default=datetime.utcnow)
    loyalty = relationship("CustomerLoyalty", back_populates="transactions")

# --- Employee Management ---

import enum as _enum

class EmployeeRole(str, _enum.Enum):
    manager           = "manager"
    waiter            = "waiter"
    chef              = "chef"
    cashier           = "cashier"
    bartender         = "bartender"
    cleaner           = "cleaner"
    warehouse_manager = "warehouse_manager"

class RequestStatus(str, _enum.Enum):
    pending  = "pending"
    approved = "approved"
    rejected = "rejected"

class RequestType(str, _enum.Enum):
    leave = "leave"
    swap  = "swap"

class ScheduleStatus(str, _enum.Enum):
    scheduled = "scheduled"
    completed = "completed"
    absent    = "absent"

class Employee(Base):
    __tablename__ = "employees"
    id           = Column(Integer, primary_key=True, index=True)
    full_name    = Column(String(200), nullable=False)
    phone        = Column(String(20), nullable=True)
    email        = Column(String(200), nullable=True)
    role         = Column(Enum(EmployeeRole), default=EmployeeRole.waiter)
    avatar_emoji = Column(String(10), default="<br>")
    hire_date    = Column(String(10), nullable=True)
    salary       = Column(Float, nullable=True)
    is_active    = Column(Boolean, default=True)
    notes        = Column(Text, nullable=True)
    username     = Column(String(100), unique=True, nullable=True)
    password_hash= Column(String(500), nullable=True)
    created_at   = Column(DateTime, default=datetime.utcnow)
    schedules      = relationship("ShiftSchedule", back_populates="employee", cascade="all, delete-orphan")
    leave_requests = relationship("LeaveRequest", back_populates="employee", foreign_keys="LeaveRequest.employee_id", cascade="all, delete-orphan")

class ShiftTemplate(Base):
    __tablename__ = "shift_templates"
    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(100), nullable=False)
    start_time = Column(String(5), nullable=False)
    end_time   = Column(String(5), nullable=False)
    color      = Column(String(20), default="#f0a830")
    is_default = Column(Boolean, default=False)
    schedules  = relationship("ShiftSchedule", back_populates="shift_template")

class ShiftSchedule(Base):
    __tablename__ = "shift_schedules"
    id                = Column(Integer, primary_key=True, index=True)
    employee_id       = Column(Integer, ForeignKey("employees.id"), nullable=False)
    shift_template_id = Column(Integer, ForeignKey("shift_templates.id"), nullable=False)
    work_date         = Column(String(10), nullable=False)
    status            = Column(Enum(ScheduleStatus), default=ScheduleStatus.scheduled)
    note              = Column(String(500), nullable=True)
    created_at        = Column(DateTime, default=datetime.utcnow)
    employee       = relationship("Employee", back_populates="schedules")
    shift_template = relationship("ShiftTemplate", back_populates="schedules")

class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    id                    = Column(Integer, primary_key=True, index=True)
    employee_id           = Column(Integer, ForeignKey("employees.id"), nullable=False)
    request_type          = Column(Enum(RequestType), nullable=False)
    from_date             = Column(String(10), nullable=False)
    to_date               = Column(String(10), nullable=False)
    reason                = Column(Text, nullable=True)
    status                = Column(Enum(RequestStatus), default=RequestStatus.pending)
    reviewed_at           = Column(DateTime, nullable=True)
    swap_with_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    swap_date             = Column(String(10), nullable=True)
    created_at            = Column(DateTime, default=datetime.utcnow)
    employee      = relationship("Employee", back_populates="leave_requests", foreign_keys=[employee_id])
    swap_employee = relationship("Employee", foreign_keys=[swap_with_employee_id])

class AttendanceRecord(Base):
    """Cham cong - diem danh ca lam"""
    __tablename__ = "attendance_records"
    id                = Column(Integer, primary_key=True, index=True)
    employee_id       = Column(Integer, ForeignKey("employees.id"), nullable=False)
    work_date         = Column(String(10), nullable=False)   # YYYY-MM-DD
    clock_in          = Column(DateTime, nullable=True)
    clock_out         = Column(DateTime, nullable=True)
    shift_schedule_id = Column(Integer, ForeignKey("shift_schedules.id"), nullable=True)
    note              = Column(String(500), nullable=True)
    created_at        = Column(DateTime, default=datetime.utcnow)
    employee = relationship("Employee")


# ─── Warehouse / Inventory Management ──────────────────────────────────────

class InventoryTransactionType(str, _enum.Enum):
    stock_in  = "stock_in"   # Nhập kho thủ công
    stock_out = "stock_out"  # Xuất kho tự động (khi duyệt đơn)
    adjust    = "adjust"     # Điều chỉnh (kiểm kê)


class Ingredient(Base):
    """Nguyên liệu trong kho"""
    __tablename__ = "ingredients"
    id               = Column(Integer, primary_key=True, index=True)
    name             = Column(String(200), nullable=False, unique=True)
    unit             = Column(String(50), nullable=False, default="kg")  # kg, gram, lít, ml, cái, hộp, gói
    quantity         = Column(Float, nullable=False, default=0.0)        # Số lượng hiện có
    low_stock_threshold = Column(Float, nullable=False, default=0.0)     # Ngưỡng cảnh báo hết
    description      = Column(Text, nullable=True)
    is_active        = Column(Boolean, default=True)
    created_at       = Column(DateTime, default=datetime.utcnow)
    updated_at       = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    menu_links       = relationship("MenuItemIngredient", back_populates="ingredient", cascade="all, delete-orphan")
    transactions     = relationship("InventoryTransaction", back_populates="ingredient")


class MenuItemIngredient(Base):
    """Liên kết giữa món ăn và nguyên liệu (công thức / định mức)"""
    __tablename__ = "menu_item_ingredients"
    id              = Column(Integer, primary_key=True, index=True)
    menu_item_id    = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    ingredient_id   = Column(Integer, ForeignKey("ingredients.id"), nullable=False)
    quantity_needed = Column(Float, nullable=False)  # Số lượng cần dùng cho 1 phần
    menu_item       = relationship("MenuItem")
    ingredient      = relationship("Ingredient", back_populates="menu_links")


class InventoryTransaction(Base):
    """Lịch sử nhập / xuất kho"""
    __tablename__ = "inventory_transactions"
    id              = Column(Integer, primary_key=True, index=True)
    ingredient_id   = Column(Integer, ForeignKey("ingredients.id"), nullable=False)
    transaction_type = Column(Enum(InventoryTransactionType), nullable=False)
    quantity_change = Column(Float, nullable=False)   # Dương = nhập, Âm = xuất
    quantity_before = Column(Float, nullable=False)
    quantity_after  = Column(Float, nullable=False)
    reason          = Column(String(500), nullable=True)  # Lý do nhập / xuất
    order_id        = Column(Integer, nullable=True)      # Liên kết đơn hàng nếu xuất kho
    performed_by    = Column(String(200), nullable=True)  # Tên người thực hiện
    created_at      = Column(DateTime, default=datetime.utcnow)
    ingredient      = relationship("Ingredient", back_populates="transactions")

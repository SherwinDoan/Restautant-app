"""
Auth router — Tach biet tai khoan Admin va Khach hang
- Admin: dang nhap bang username/password tu .env
- Customer: dang ky, dang nhap bang so dien thoai + password (argon2 hash)
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from datetime import datetime, timedelta
from pydantic import BaseModel
from typing import Optional
import os
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError

from models import Customer, Employee, get_db

router = APIRouter(tags=["auth"])
ph = PasswordHasher()

SECRET_KEY = os.getenv("SECRET_KEY", "restaurant_secret_key_2024")
ALGORITHM = "HS256"
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


# ─── Pydantic schemas ─────────────────────────────────────────────────────────
class AdminLoginRequest(BaseModel):
    username: str
    password: str

class CustomerRegisterRequest(BaseModel):
    full_name: str
    phone: str
    password: str
    email: Optional[str] = None

class CustomerLoginRequest(BaseModel):
    phone: str
    password: str

class UnifiedLoginRequest(BaseModel):
    identifier: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    name: str
    phone: Optional[str] = None
    emp_id: Optional[int] = None


class StaffLoginRequest(BaseModel):
    username: str
    password: str


class StaffSetCredentials(BaseModel):
    username: str
    password: str


# ─── Helpers ──────────────────────────────────────────────────────────────────
def create_token(data: dict, expire_hours: int = 24) -> str:
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(hours=expire_hours)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_password(plain: str, hashed: str) -> bool:
    try:
        ph.verify(hashed, plain)
        return True
    except (VerifyMismatchError, InvalidHashError, Exception):
        return False

def hash_password(password: str) -> str:
    return ph.hash(password)


# ─── Unified Login ────────────────────────────────────────────────────────────
@router.post("/auth/unified-login", response_model=TokenResponse)
def unified_login(data: UnifiedLoginRequest, db: Session = Depends(get_db)):
    """Dang nhap hop nhat cho Khach, Nhan vien, va Quan ly"""
    ident = data.identifier.strip()
    pwd = data.password
    
    # 1. Check Admin
    if ident == ADMIN_USERNAME and pwd == ADMIN_PASSWORD:
        token = create_token({"sub": ident, "role": "admin"})
        return TokenResponse(access_token=token, role="admin", name="Quan lý")
    
    # 2. Check Employee (Staff or Warehouse)
    emp = db.query(Employee).filter(Employee.username == ident, Employee.is_active == True).first()
    if emp and emp.password_hash and verify_password(pwd, emp.password_hash):
        # Lấy giá trị role an toàn (xử lý cả Enum lẫn string)
        emp_role_val = emp.role.value if hasattr(emp.role, 'value') else str(emp.role)
        if emp_role_val == "warehouse_manager":
            token = create_token({"sub": str(emp.id), "role": "warehouse", "emp_role": emp_role_val})
            return TokenResponse(access_token=token, role="warehouse", name=emp.full_name, emp_id=emp.id)
        # Nhúng emp_role thực (chef, waiter, cashier...) vào JWT để frontend phân quyền
        token = create_token({"sub": str(emp.id), "role": "staff", "emp_role": emp_role_val})
        return TokenResponse(access_token=token, role="staff", name=emp.full_name, emp_id=emp.id)

    # 3. Check Customer (via phone)
    cus = db.query(Customer).filter(Customer.phone == ident).first()
    if cus and verify_password(pwd, cus.hashed_password):
        token = create_token({"sub": str(cus.id), "role": "customer", "phone": cus.phone})
        return TokenResponse(access_token=token, role="customer", name=cus.full_name, phone=cus.phone)

    raise HTTPException(status_code=401, detail="Sai thông tin đăng nhập hoặc mật khẩu")


# ─── Admin Login ──────────────────────────────────────────────────────────────
@router.post("/auth/admin/login", response_model=TokenResponse)
def admin_login(data: AdminLoginRequest):
    """Dang nhap tai khoan quan ly"""
    if data.username != ADMIN_USERNAME or data.password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Sai ten dang nhap hoac mat khau quan ly")
    token = create_token({"sub": data.username, "role": "admin"})
    return TokenResponse(access_token=token, role="admin", name="Quan ly")


# ─── Customer Register ────────────────────────────────────────────────────────
@router.post("/auth/customer/register", response_model=TokenResponse)
def customer_register(data: CustomerRegisterRequest, db: Session = Depends(get_db)):
    """Dang ky tai khoan khach hang moi"""
    existing = db.query(Customer).filter(Customer.phone == data.phone).first()
    if existing:
        raise HTTPException(status_code=400, detail="So dien thoai nay da duoc dang ky")
    if data.email:
        existing_email = db.query(Customer).filter(Customer.email == data.email).first()
        if existing_email:
            raise HTTPException(status_code=400, detail="Email nay da duoc dang ky")

    customer = Customer(
        full_name=data.full_name,
        phone=data.phone,
        email=data.email,
        hashed_password=hash_password(data.password)
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)

    token = create_token({"sub": str(customer.id), "role": "customer", "name": customer.full_name})
    return TokenResponse(access_token=token, role="customer", name=customer.full_name, phone=customer.phone)


# ─── Customer Login ───────────────────────────────────────────────────────────
@router.post("/auth/customer/login", response_model=TokenResponse)
def customer_login(data: CustomerLoginRequest, db: Session = Depends(get_db)):
    """Dang nhap tai khoan khach hang"""
    customer = db.query(Customer).filter(Customer.phone == data.phone).first()
    if not customer or not verify_password(data.password, customer.hashed_password):
        raise HTTPException(status_code=401, detail="So dien thoai hoac mat khau khong dung")
    if not customer.is_active:
        raise HTTPException(status_code=403, detail="Tai khoan da bi vo hieu hoa")

    token = create_token({"sub": str(customer.id), "role": "customer", "name": customer.full_name})
    return TokenResponse(access_token=token, role="customer", name=customer.full_name, phone=customer.phone)


# ─── Get customer info (via token in header) ──────────────────────────────────
@router.get("/auth/customer/me")
def get_customer_me(token: str = "", db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        customer_id = int(payload.get("sub"))
        if payload.get("role") != "customer":
            raise HTTPException(status_code=403)
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Khong tim thay tai khoan")
        return {"id": customer.id, "full_name": customer.full_name, "phone": customer.phone,
                "email": customer.email, "created_at": customer.created_at}
    except JWTError:
        raise HTTPException(status_code=401, detail="Token khong hop le")


# ─── Admin: list customers ────────────────────────────────────────────────────
@router.get("/admin/customers")
def list_customers(db: Session = Depends(get_db)):
    customers = db.query(Customer).all()
    return [{"id": c.id, "full_name": c.full_name, "phone": c.phone,
             "email": c.email, "is_active": c.is_active, "created_at": c.created_at}
            for c in customers]


# ─── Staff Login ──────────────────────────────────────────────────────────────
@router.post("/auth/staff/login", response_model=TokenResponse)
def staff_login(data: StaffLoginRequest, db: Session = Depends(get_db)):
    """Nhan vien dang nhap bang username/password"""
    emp = db.query(Employee).filter(
        Employee.username == data.username,
        Employee.is_active == True
    ).first()
    if not emp or not emp.password_hash:
        raise HTTPException(status_code=401, detail="Tai khoan khong ton tai hoac chua duoc cap mat khau")
    if not verify_password(data.password, emp.password_hash):
        raise HTTPException(status_code=401, detail="Sai ten dang nhap hoac mat khau")
    token = create_token({"sub": str(emp.id), "role": "staff", "name": emp.full_name}, expire_hours=12)
    return TokenResponse(access_token=token, role="staff", name=emp.full_name, emp_id=emp.id)


@router.get("/auth/staff/me")
def get_staff_me(token: str = "", db: Session = Depends(get_db)):
    """Lay thong tin nhan vien hien tai qua token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("role") != "staff":
            raise HTTPException(status_code=403, detail="Khong co quyen truy cap")
        emp_id = int(payload.get("sub"))
        emp = db.query(Employee).filter(Employee.id == emp_id, Employee.is_active == True).first()
        if not emp:
            raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")
        return {
            "id": emp.id, "full_name": emp.full_name, "role": emp.role,
            "avatar_emoji": emp.avatar_emoji, "phone": emp.phone,
            "hire_date": emp.hire_date, "username": emp.username,
        }
    except JWTError:
        raise HTTPException(status_code=401, detail="Token khong hop le hoac het han")


# ─── Admin: Set staff credentials ─────────────────────────────────────────────
@router.post("/auth/staff/{emp_id}/credentials")
def set_staff_credentials(emp_id: int, data: StaffSetCredentials, db: Session = Depends(get_db)):
    """Admin tao hoac cap nhat username/password cho nhan vien"""
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")
    # Check username unique (exclude self)
    conflict = db.query(Employee).filter(
        Employee.username == data.username,
        Employee.id != emp_id
    ).first()
    if conflict:
        raise HTTPException(status_code=400, detail=f"Username '{data.username}' da duoc su dung")
    emp.username = data.username
    emp.password_hash = hash_password(data.password)
    db.commit()
    return {"message": f"Da cap nhat thong tin dang nhap cho {emp.full_name}", "username": emp.username}


@router.delete("/auth/staff/{emp_id}/credentials")
def remove_staff_credentials(emp_id: int, db: Session = Depends(get_db)):
    """Admin xoa quyen dang nhap cua nhan vien"""
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")
    emp.username = None
    emp.password_hash = None
    db.commit()
    return {"message": f"Da xoa quyen dang nhap cua {emp.full_name}"}

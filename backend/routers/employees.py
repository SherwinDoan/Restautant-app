"""
Employee Management Router — Quan ly nhan vien
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date, timedelta

from models import (
    get_db, Employee, EmployeeRole, ShiftTemplate, ShiftSchedule,
    LeaveRequest, RequestStatus, RequestType, ScheduleStatus
)

router = APIRouter(prefix="/employees", tags=["employees"])


# ─── Seed 3 default shifts on first use ──────────────────────────────────────

DEFAULT_SHIFTS = [
    {"name": "Ca sang",   "start_time": "06:00", "end_time": "14:00", "color": "#f0a830", "is_default": True},
    {"name": "Ca chieu",  "start_time": "14:00", "end_time": "22:00", "color": "#74c0fc", "is_default": True},
    {"name": "Ca dem",    "start_time": "22:00", "end_time": "06:00", "color": "#b197fc", "is_default": True},
]

def seed_default_shifts(db: Session):
    if db.query(ShiftTemplate).count() == 0:
        for s in DEFAULT_SHIFTS:
            db.add(ShiftTemplate(**s))
        db.commit()


# ─── Pydantic schemas ─────────────────────────────────────────────────────────

class EmployeeCreate(BaseModel):
    full_name:    str
    phone:        Optional[str] = None
    email:        Optional[str] = None
    role:         str = "waiter"
    avatar_emoji: Optional[str] = None
    hire_date:    Optional[str] = None
    salary:       Optional[float] = None
    notes:        Optional[str] = None


class EmployeeUpdate(BaseModel):
    full_name:    Optional[str] = None
    phone:        Optional[str] = None
    email:        Optional[str] = None
    role:         Optional[str] = None
    avatar_emoji: Optional[str] = None
    hire_date:    Optional[str] = None
    salary:       Optional[float] = None
    is_active:    Optional[bool] = None
    notes:        Optional[str] = None


class ShiftTemplateCreate(BaseModel):
    name:       str
    start_time: str
    end_time:   str
    color:      Optional[str] = "#f0a830"


class ShiftTemplateUpdate(BaseModel):
    name:       Optional[str] = None
    start_time: Optional[str] = None
    end_time:   Optional[str] = None
    color:      Optional[str] = None


class ScheduleCreate(BaseModel):
    employee_id:       int
    shift_template_id: int
    work_date:         str   # YYYY-MM-DD
    note:              Optional[str] = None


class ScheduleStatusUpdate(BaseModel):
    status: str   # scheduled | completed | absent


class LeaveRequestCreate(BaseModel):
    employee_id:           int
    request_type:          str   # leave | swap
    from_date:             str
    to_date:               str
    reason:                Optional[str] = None
    swap_with_employee_id: Optional[int] = None
    swap_date:             Optional[str] = None


class LeaveRequestReview(BaseModel):
    status: str   # approved | rejected


# ─── Helpers ──────────────────────────────────────────────────────────────────

ROLE_LABELS = {
    "manager": "Quan ly", "waiter": "Phuc vu", "chef": "Bep truong",
    "cashier": "Thu ngan", "bartender": "Bartender", "cleaner": "Ve sinh",
    "warehouse_manager": "Quan ly kho"
}
ROLE_EMOJIS = {
    "manager": "👔", "waiter": "🍽️", "chef": "👨‍🍳",
    "cashier": "💰", "bartender": "🍸", "cleaner": "🧹",
    "warehouse_manager": "📦"
}


def fmt_employee(e: Employee):
    return {
        "id": e.id, "full_name": e.full_name, "phone": e.phone, "email": e.email,
        "role": e.role, "role_label": ROLE_LABELS.get(e.role, e.role),
        "role_emoji": ROLE_EMOJIS.get(e.role, "👤"),
        "avatar_emoji": e.avatar_emoji or ROLE_EMOJIS.get(e.role, "👤"),
        "hire_date": e.hire_date, "salary": e.salary,
        "is_active": e.is_active, "notes": e.notes, "created_at": e.created_at,
    }


def fmt_shift(s: ShiftTemplate):
    return {
        "id": s.id, "name": s.name, "start_time": s.start_time,
        "end_time": s.end_time, "color": s.color, "is_default": s.is_default,
    }


def fmt_schedule(sc: ShiftSchedule):
    return {
        "id": sc.id,
        "employee_id": sc.employee_id,
        "employee_name": sc.employee.full_name if sc.employee else "",
        "shift_template_id": sc.shift_template_id,
        "shift_name": sc.shift_template.name if sc.shift_template else "",
        "shift_color": sc.shift_template.color if sc.shift_template else "#ccc",
        "start_time": sc.shift_template.start_time if sc.shift_template else "",
        "end_time": sc.shift_template.end_time if sc.shift_template else "",
        "work_date": sc.work_date, "status": sc.status, "note": sc.note,
    }


def fmt_request(r: LeaveRequest):
    return {
        "id": r.id,
        "employee_id": r.employee_id,
        "employee_name": r.employee.full_name if r.employee else "",
        "request_type": r.request_type,
        "from_date": r.from_date, "to_date": r.to_date,
        "reason": r.reason, "status": r.status,
        "reviewed_at": r.reviewed_at,
        "swap_with_employee_id": r.swap_with_employee_id,
        "swap_with_name": r.swap_employee.full_name if r.swap_employee else None,
        "swap_date": r.swap_date,
        "created_at": r.created_at,
    }


# ─── Employees CRUD ───────────────────────────────────────────────────────────

@router.get("")
def list_employees(active_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(Employee)
    if active_only:
        q = q.filter(Employee.is_active == True)
    return [fmt_employee(e) for e in q.order_by(Employee.full_name).all()]


@router.post("")
def create_employee(data: EmployeeCreate, db: Session = Depends(get_db)):
    emp = Employee(**data.dict())
    if not emp.avatar_emoji:
        emp.avatar_emoji = ROLE_EMOJIS.get(data.role, "👤")
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return fmt_employee(emp)


@router.get("/{emp_id}")
def get_employee(emp_id: int, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")
    return fmt_employee(emp)


@router.put("/{emp_id}")
def update_employee(emp_id: int, data: EmployeeUpdate, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")
    for field, val in data.dict(exclude_none=True).items():
        setattr(emp, field, val)
    db.commit()
    db.refresh(emp)
    return fmt_employee(emp)


@router.delete("/{emp_id}")
def delete_employee(emp_id: int, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")
    db.delete(emp)
    db.commit()
    return {"message": f"Da xoa nhan vien {emp.full_name}"}


# ─── Shift Templates ──────────────────────────────────────────────────────────

@router.get("/shifts/templates")
def list_shift_templates(db: Session = Depends(get_db)):
    seed_default_shifts(db)
    return [fmt_shift(s) for s in db.query(ShiftTemplate).all()]


@router.post("/shifts/templates")
def create_shift_template(data: ShiftTemplateCreate, db: Session = Depends(get_db)):
    shift = ShiftTemplate(**data.dict())
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return fmt_shift(shift)


@router.put("/shifts/templates/{shift_id}")
def update_shift_template(shift_id: int, data: ShiftTemplateUpdate, db: Session = Depends(get_db)):
    shift = db.query(ShiftTemplate).filter(ShiftTemplate.id == shift_id).first()
    if not shift:
        raise HTTPException(status_code=404, detail="Khong tim thay ca lam")
    for field, val in data.dict(exclude_none=True).items():
        setattr(shift, field, val)
    db.commit()
    return fmt_shift(shift)


@router.delete("/shifts/templates/{shift_id}")
def delete_shift_template(shift_id: int, db: Session = Depends(get_db)):
    shift = db.query(ShiftTemplate).filter(ShiftTemplate.id == shift_id).first()
    if not shift:
        raise HTTPException(status_code=404, detail="Khong tim thay ca lam")
    if shift.is_default:
        raise HTTPException(status_code=400, detail="Khong the xoa ca mac dinh")
    db.delete(shift)
    db.commit()
    return {"message": "Da xoa ca lam"}


# ─── Schedule ─────────────────────────────────────────────────────────────────

@router.get("/schedule/week")
def get_weekly_schedule(week_start: str, db: Session = Depends(get_db)):
    """
    week_start: YYYY-MM-DD (Monday)
    Returns schedules for that week (7 days)
    """
    try:
        start = date.fromisoformat(week_start)
    except ValueError:
        raise HTTPException(status_code=400, detail="Dinh dang ngay khong hop le (YYYY-MM-DD)")

    dates = [(start + timedelta(days=i)).isoformat() for i in range(7)]
    schedules = db.query(ShiftSchedule).filter(
        ShiftSchedule.work_date.in_(dates)
    ).all()
    employees = db.query(Employee).filter(Employee.is_active == True).order_by(Employee.full_name).all()
    shifts = db.query(ShiftTemplate).all()

    return {
        "week_start": week_start,
        "dates": dates,
        "employees": [fmt_employee(e) for e in employees],
        "shifts": [fmt_shift(s) for s in shifts],
        "schedules": [fmt_schedule(sc) for sc in schedules],
    }


@router.post("/schedule")
def create_schedule(data: ScheduleCreate, db: Session = Depends(get_db)):
    # Kiem tra trung lich: cung nhan vien, cung ngay, cung ca
    existing = db.query(ShiftSchedule).filter(
        ShiftSchedule.employee_id == data.employee_id,
        ShiftSchedule.shift_template_id == data.shift_template_id,
        ShiftSchedule.work_date == data.work_date,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Nhan vien nay da duoc xep ca nay trong ngay nay")

    sc = ShiftSchedule(**data.dict())
    db.add(sc)
    db.commit()
    db.refresh(sc)
    return fmt_schedule(sc)


@router.patch("/schedule/{schedule_id}/status")
def update_schedule_status(schedule_id: int, data: ScheduleStatusUpdate, db: Session = Depends(get_db)):
    sc = db.query(ShiftSchedule).filter(ShiftSchedule.id == schedule_id).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Khong tim thay lich ca")
    sc.status = data.status
    db.commit()
    return fmt_schedule(sc)


@router.delete("/schedule/{schedule_id}")
def delete_schedule(schedule_id: int, db: Session = Depends(get_db)):
    sc = db.query(ShiftSchedule).filter(ShiftSchedule.id == schedule_id).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Khong tim thay lich ca")
    db.delete(sc)
    db.commit()
    return {"message": "Da xoa lich ca"}


# ─── Leave / Swap Requests ────────────────────────────────────────────────────

@router.get("/requests/all")
def list_requests(status: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(LeaveRequest)
    if status:
        q = q.filter(LeaveRequest.status == status)
    return [fmt_request(r) for r in q.order_by(LeaveRequest.created_at.desc()).all()]


@router.post("/requests")
def create_request(data: LeaveRequestCreate, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == data.employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")
    req = LeaveRequest(**data.dict())
    db.add(req)
    db.commit()
    db.refresh(req)
    return fmt_request(req)


@router.patch("/requests/{req_id}")
def review_request(req_id: int, data: LeaveRequestReview, db: Session = Depends(get_db)):
    req = db.query(LeaveRequest).filter(LeaveRequest.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Khong tim thay yeu cau")
    if data.status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Trang thai khong hop le")
    req.status = data.status
    req.reviewed_at = datetime.utcnow()
    db.commit()
    action = "Duyet" if data.status == "approved" else "Tu choi"
    return {"message": f"{action} yeu cau thanh cong", "status": req.status}


@router.delete("/requests/{req_id}")
def delete_request(req_id: int, db: Session = Depends(get_db)):
    req = db.query(LeaveRequest).filter(LeaveRequest.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Khong tim thay yeu cau")
    db.delete(req)
    db.commit()
    return {"message": "Da xoa yeu cau"}


# ─── Dashboard stats ──────────────────────────────────────────────────────────

@router.get("/stats/overview")
def employee_stats(db: Session = Depends(get_db)):
    total = db.query(Employee).count()
    active = db.query(Employee).filter(Employee.is_active == True).count()
    pending_requests = db.query(LeaveRequest).filter(LeaveRequest.status == "pending").count()

    today = date.today().isoformat()
    on_duty_today = db.query(ShiftSchedule).filter(ShiftSchedule.work_date == today).count()

    role_stats = {}
    for role in ["manager", "waiter", "chef", "cashier", "bartender", "cleaner"]:
        role_stats[role] = db.query(Employee).filter(
            Employee.role == role, Employee.is_active == True
        ).count()

    return {
        "total": total,
        "active": active,
        "inactive": total - active,
        "pending_requests": pending_requests,
        "on_duty_today": on_duty_today,
        "role_stats": role_stats,
    }

# --- Staff Portal Endpoints ---

from models import AttendanceRecord

class AttendanceClockIn(BaseModel):
    shift_schedule_id: Optional[int] = None
    note: Optional[str] = None

class AttendanceClockOut(BaseModel):
    note: Optional[str] = None


@router.get("/{emp_id}/my-schedule")
def get_my_schedule(emp_id: int, week_start: Optional[str] = None, db: Session = Depends(get_db)):
    """Staff: Xem lich ca cua ban than trong 2 tuan"""
    emp = db.query(Employee).filter(Employee.id == emp_id, Employee.is_active == True).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    if week_start:
        try:
            start = date.fromisoformat(week_start)
        except ValueError:
            start = date.today()
            # go back to Monday
            start -= timedelta(days=start.weekday())
    else:
        today = date.today()
        start = today - timedelta(days=today.weekday())

    dates = [(start + timedelta(days=i)).isoformat() for i in range(14)]  # 2 weeks
    schedules = db.query(ShiftSchedule).filter(
        ShiftSchedule.employee_id == emp_id,
        ShiftSchedule.work_date.in_(dates)
    ).order_by(ShiftSchedule.work_date).all()

    return {
        "employee": fmt_employee(emp),
        "schedules": [fmt_schedule(sc) for sc in schedules],
        "week_start": start.isoformat(),
        "dates": dates,
    }


@router.get("/{emp_id}/my-requests")
def get_my_requests(emp_id: int, db: Session = Depends(get_db)):
    """Staff: Xem cac yeu cau cua ban than"""
    reqs = db.query(LeaveRequest).filter(
        LeaveRequest.employee_id == emp_id
    ).order_by(LeaveRequest.created_at.desc()).all()
    return [fmt_request(r) for r in reqs]


@router.get("/{emp_id}/attendance")
def get_attendance(emp_id: int, month: Optional[str] = None, db: Session = Depends(get_db)):
    """Staff: Xem lich su cham cong"""
    q = db.query(AttendanceRecord).filter(AttendanceRecord.employee_id == emp_id)
    if month:
        q = q.filter(AttendanceRecord.work_date.like(f"{month}%"))
    records = q.order_by(AttendanceRecord.work_date.desc()).limit(60).all()
    return [{
        "id": r.id,
        "work_date": r.work_date,
        "clock_in": r.clock_in,
        "clock_out": r.clock_out,
        "shift_schedule_id": r.shift_schedule_id,
        "note": r.note,
        "hours_worked": round((r.clock_out - r.clock_in).total_seconds() / 3600, 2)
                        if r.clock_in and r.clock_out else None,
    } for r in records]


@router.post("/{emp_id}/clock-in")
def clock_in(emp_id: int, data: AttendanceClockIn, db: Session = Depends(get_db)):
    """Staff: Diem danh vao ca"""
    emp = db.query(Employee).filter(Employee.id == emp_id, Employee.is_active == True).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    today = date.today().isoformat()
    # Kiem tra da clock-in chua
    existing = db.query(AttendanceRecord).filter(
        AttendanceRecord.employee_id == emp_id,
        AttendanceRecord.work_date == today,
        AttendanceRecord.clock_out == None
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Ban da diem danh vao ca roi! Hay diem danh ra truoc.")

    record = AttendanceRecord(
        employee_id=emp_id,
        work_date=today,
        clock_in=datetime.utcnow(),
        shift_schedule_id=data.shift_schedule_id,
        note=data.note,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "message": f"Diem danh vao ca thanh cong!",
        "clock_in": record.clock_in,
        "record_id": record.id,
    }


@router.post("/{emp_id}/clock-out")
def clock_out(emp_id: int, data: AttendanceClockOut, db: Session = Depends(get_db)):
    """Staff: Diem danh ra ca"""
    today = date.today().isoformat()
    record = db.query(AttendanceRecord).filter(
        AttendanceRecord.employee_id == emp_id,
        AttendanceRecord.work_date == today,
        AttendanceRecord.clock_out == None
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Khong tim thay ban ghi vao ca hom nay")

    record.clock_out = datetime.utcnow()
    if data.note:
        record.note = (record.note or "") + " | Ra ca: " + data.note
    db.commit()
    hours = round((record.clock_out - record.clock_in).total_seconds() / 3600, 2)
    return {
        "message": f"Diem danh ra ca thanh cong! Tong: {hours}h",
        "clock_out": record.clock_out,
        "hours_worked": hours,
    }


@router.get("/{emp_id}/today-status")
def get_today_status(emp_id: int, db: Session = Depends(get_db)):
    """Staff: Kiem tra trang thai diem danh hom nay"""
    today = date.today().isoformat()
    record = db.query(AttendanceRecord).filter(
        AttendanceRecord.employee_id == emp_id,
        AttendanceRecord.work_date == today
    ).order_by(AttendanceRecord.id.desc()).first()

    schedule_today = db.query(ShiftSchedule).filter(
        ShiftSchedule.employee_id == emp_id,
        ShiftSchedule.work_date == today
    ).all()

    return {
        "today": today,
        "schedule_today": [fmt_schedule(sc) for sc in schedule_today],
        "attendance": {
            "record_id": record.id if record else None,
            "clock_in": record.clock_in if record else None,
            "clock_out": record.clock_out if record else None,
            "is_clocked_in": record is not None and record.clock_out is None,
            "hours_worked": round((record.clock_out - record.clock_in).total_seconds() / 3600, 2)
                            if record and record.clock_in and record.clock_out else None,
        } if record else {
            "record_id": None, "clock_in": None, "clock_out": None,
            "is_clocked_in": False, "hours_worked": None,
        }
    }

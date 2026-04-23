from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from models import Reservation, Table, TableStatus, ReservationStatus, get_db
from schemas import ReservationCreate, ReservationStatusUpdate, ReservationOut

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("", response_model=ReservationOut)
def create_reservation(data: ReservationCreate, db: Session = Depends(get_db)):
    # Find an available table with enough capacity
    available_table = db.query(Table).filter(
        Table.status == TableStatus.available,
        Table.capacity >= data.guests
    ).first()

    reservation = Reservation(
        table_id=available_table.id if available_table else None,
        customer_name=data.customer_name,
        customer_phone=data.customer_phone,
        customer_email=data.customer_email,
        guests=data.guests,
        date=data.date,
        time=data.time,
        note=data.note
    )
    db.add(reservation)

    if available_table:
        available_table.status = TableStatus.reserved

    db.commit()
    db.refresh(reservation)
    return reservation


@router.get("", response_model=List[ReservationOut])
def get_reservations(
    status: Optional[str] = None,
    date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    q = db.query(Reservation)
    if status:
        q = q.filter(Reservation.status == status)
    if date:
        q = q.filter(Reservation.date == date)
    return q.order_by(Reservation.date, Reservation.time).all()


@router.get("/{res_id}", response_model=ReservationOut)
def get_reservation(res_id: int, db: Session = Depends(get_db)):
    res = db.query(Reservation).filter(Reservation.id == res_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Không tìm thấy đặt bàn")
    return res


@router.patch("/{res_id}/status", response_model=ReservationOut)
def update_reservation_status(res_id: int, data: ReservationStatusUpdate, db: Session = Depends(get_db)):
    res = db.query(Reservation).filter(Reservation.id == res_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Không tìm thấy đặt bàn")
    res.status = data.status

    # Release table if cancelled
    if data.status == ReservationStatus.cancelled and res.table_id:
        table = db.query(Table).filter(Table.id == res.table_id).first()
        if table and table.status == TableStatus.reserved:
            table.status = TableStatus.available

    db.commit()
    db.refresh(res)
    return res

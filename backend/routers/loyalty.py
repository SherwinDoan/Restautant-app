"""
Loyalty Program Router — Chương trình khách hàng thân thiết
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import math

from models import (
    get_db, Customer, CustomerLoyalty, LoyaltyConfig,
    LoyaltyReward, LoyaltyTransaction
)
from routers.auth import SECRET_KEY, ALGORITHM
from jose import jwt, JWTError

router = APIRouter(prefix="/loyalty", tags=["loyalty"])


# ─── Pydantic schemas ────────────────────────────────────────────────────────

class LoyaltyConfigUpdate(BaseModel):
    spend_per_point: Optional[float] = None
    silver_threshold: Optional[int] = None
    gold_threshold: Optional[int] = None
    vip_threshold: Optional[int] = None
    birthday_bonus_points: Optional[int] = None


class RewardCreate(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = "🎁"
    points_required: int
    reward_type: str = "voucher"
    reward_value: float = 0.0
    min_tier: str = "bronze"
    stock: int = -1


class RewardUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    points_required: Optional[int] = None
    reward_type: Optional[str] = None
    reward_value: Optional[float] = None
    min_tier: Optional[str] = None
    is_active: Optional[bool] = None
    stock: Optional[int] = None


class BirthdayUpdate(BaseModel):
    birthday: Optional[str] = None  # MM-DD format


# ─── Helpers ─────────────────────────────────────────────────────────────────

TIER_ORDER = ["bronze", "silver", "gold", "vip"]


def get_config(db: Session) -> LoyaltyConfig:
    """Lấy (hoặc tạo mới) cấu hình loyalty"""
    cfg = db.query(LoyaltyConfig).first()
    if not cfg:
        cfg = LoyaltyConfig()
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def compute_tier(lifetime_points: int, cfg: LoyaltyConfig) -> str:
    if lifetime_points >= cfg.vip_threshold:
        return "vip"
    elif lifetime_points >= cfg.gold_threshold:
        return "gold"
    elif lifetime_points >= cfg.silver_threshold:
        return "silver"
    return "bronze"


def get_or_create_loyalty(customer_id: int, phone: str, db: Session) -> CustomerLoyalty:
    loyalty = db.query(CustomerLoyalty).filter(CustomerLoyalty.customer_id == customer_id).first()
    if not loyalty:
        loyalty = CustomerLoyalty(customer_id=customer_id, phone=phone)
        db.add(loyalty)
        db.commit()
        db.refresh(loyalty)
    return loyalty


def get_customer_from_token(token: str, db: Session) -> Customer:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("role") != "customer":
            raise HTTPException(status_code=403, detail="Chỉ dành cho khách hàng")
        customer_id = int(payload.get("sub"))
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")
        return customer
    except JWTError:
        raise HTTPException(status_code=401, detail="Token không hợp lệ")


def tier_meets_requirement(customer_tier: str, required_tier: str) -> bool:
    ci = TIER_ORDER.index(customer_tier) if customer_tier in TIER_ORDER else 0
    ri = TIER_ORDER.index(required_tier) if required_tier in TIER_ORDER else 0
    return ci >= ri


# ─── Public: Config & Rewards ────────────────────────────────────────────────

@router.get("/config")
def get_loyalty_config(db: Session = Depends(get_db)):
    """Lấy cấu hình tích điểm hiện tại"""
    cfg = get_config(db)
    return {
        "spend_per_point": cfg.spend_per_point,
        "bronze_threshold": cfg.bronze_threshold,
        "silver_threshold": cfg.silver_threshold,
        "gold_threshold": cfg.gold_threshold,
        "vip_threshold": cfg.vip_threshold,
        "birthday_bonus_points": cfg.birthday_bonus_points,
    }


@router.put("/config")
def update_loyalty_config(data: LoyaltyConfigUpdate, db: Session = Depends(get_db)):
    """Admin: Cập nhật cấu hình tích điểm"""
    cfg = get_config(db)
    if data.spend_per_point is not None:
        cfg.spend_per_point = data.spend_per_point
    if data.silver_threshold is not None:
        cfg.silver_threshold = data.silver_threshold
    if data.gold_threshold is not None:
        cfg.gold_threshold = data.gold_threshold
    if data.vip_threshold is not None:
        cfg.vip_threshold = data.vip_threshold
    if data.birthday_bonus_points is not None:
        cfg.birthday_bonus_points = data.birthday_bonus_points
    db.commit()
    return {"message": "Đã cập nhật cấu hình"}


@router.get("/rewards")
def list_rewards(db: Session = Depends(get_db)):
    """Danh sách phần thưởng có thể đổi"""
    rewards = db.query(LoyaltyReward).filter(LoyaltyReward.is_active == True).all()
    return [{
        "id": r.id, "name": r.name, "description": r.description,
        "image_url": r.image_url, "points_required": r.points_required,
        "reward_type": r.reward_type, "reward_value": r.reward_value,
        "min_tier": r.min_tier, "stock": r.stock, "is_active": r.is_active,
    } for r in rewards]


@router.get("/rewards/all")
def list_all_rewards(db: Session = Depends(get_db)):
    """Admin: Tất cả phần thưởng kể cả đã tắt"""
    rewards = db.query(LoyaltyReward).all()
    return [{
        "id": r.id, "name": r.name, "description": r.description,
        "image_url": r.image_url, "points_required": r.points_required,
        "reward_type": r.reward_type, "reward_value": r.reward_value,
        "min_tier": r.min_tier, "stock": r.stock, "is_active": r.is_active,
        "created_at": r.created_at,
    } for r in rewards]


@router.post("/rewards")
def create_reward(data: RewardCreate, db: Session = Depends(get_db)):
    """Admin: Tạo phần thưởng mới"""
    reward = LoyaltyReward(**data.dict())
    db.add(reward)
    db.commit()
    db.refresh(reward)
    return {"id": reward.id, "message": "Đã tạo phần thưởng"}


@router.put("/rewards/{reward_id}")
def update_reward(reward_id: int, data: RewardUpdate, db: Session = Depends(get_db)):
    """Admin: Cập nhật phần thưởng"""
    reward = db.query(LoyaltyReward).filter(LoyaltyReward.id == reward_id).first()
    if not reward:
        raise HTTPException(status_code=404, detail="Không tìm thấy phần thưởng")
    for field, val in data.dict(exclude_none=True).items():
        setattr(reward, field, val)
    db.commit()
    return {"message": "Đã cập nhật"}


@router.delete("/rewards/{reward_id}")
def delete_reward(reward_id: int, db: Session = Depends(get_db)):
    """Admin: Xoá phần thưởng"""
    reward = db.query(LoyaltyReward).filter(LoyaltyReward.id == reward_id).first()
    if not reward:
        raise HTTPException(status_code=404, detail="Không tìm thấy phần thưởng")
    db.delete(reward)
    db.commit()
    return {"message": "Đã xoá"}


# ─── Customer: Xem thông tin loyalty ─────────────────────────────────────────

@router.get("/me")
def get_my_loyalty(token: str = "", db: Session = Depends(get_db)):
    """Khách: Xem điểm và hạng thành viên"""
    customer = get_customer_from_token(token, db)
    loyalty = get_or_create_loyalty(customer.id, customer.phone, db)
    cfg = get_config(db)

    # Tính điểm cần để lên hạng tiếp
    tier_thresholds = {
        "bronze": cfg.silver_threshold,
        "silver": cfg.gold_threshold,
        "gold": cfg.vip_threshold,
        "vip": None,
    }
    next_tier_threshold = tier_thresholds.get(loyalty.tier)
    points_to_next = (next_tier_threshold - loyalty.lifetime_points) if next_tier_threshold else 0

    # Kiểm tra sinh nhật hôm nay
    today = datetime.now()
    is_birthday = False
    if loyalty.birthday:
        try:
            bday_month, bday_day = loyalty.birthday.split("-")
            is_birthday = (int(bday_month) == today.month and int(bday_day) == today.day)
        except Exception:
            pass

    # Tặng điểm sinh nhật nếu chưa tặng năm nay
    if is_birthday and loyalty.birthday_bonus_given_year != today.year:
        bonus = cfg.birthday_bonus_points
        loyalty.points_balance += bonus
        loyalty.lifetime_points += bonus
        loyalty.birthday_bonus_given_year = today.year
        tx = LoyaltyTransaction(
            loyalty_id=loyalty.id,
            type="bonus",
            points=bonus,
            description=f"🎂 Điểm thưởng sinh nhật năm {today.year}",
        )
        db.add(tx)
        db.commit()
        db.refresh(loyalty)

    return {
        "customer_name": customer.full_name,
        "phone": customer.phone,
        "points_balance": loyalty.points_balance,
        "lifetime_points": loyalty.lifetime_points,
        "points_redeemed": loyalty.points_redeemed,
        "tier": loyalty.tier,
        "birthday": loyalty.birthday,
        "is_birthday_today": is_birthday,
        "points_to_next_tier": points_to_next,
        "next_tier": {"bronze": "silver", "silver": "gold", "gold": "vip", "vip": None}.get(loyalty.tier),
        "joined_at": loyalty.joined_at,
    }


@router.get("/me/transactions")
def get_my_transactions(token: str = "", limit: int = 30, db: Session = Depends(get_db)):
    """Khách: Xem lịch sử giao dịch điểm"""
    customer = get_customer_from_token(token, db)
    loyalty = get_or_create_loyalty(customer.id, customer.phone, db)
    txs = (db.query(LoyaltyTransaction)
           .filter(LoyaltyTransaction.loyalty_id == loyalty.id)
           .order_by(LoyaltyTransaction.created_at.desc())
           .limit(limit).all())
    return [{
        "id": t.id, "type": t.type, "points": t.points,
        "description": t.description, "created_at": t.created_at,
    } for t in txs]


@router.patch("/me/birthday")
def update_birthday(data: BirthdayUpdate, token: str = "", db: Session = Depends(get_db)):
    """Khách: Cập nhật ngày sinh nhật"""
    customer = get_customer_from_token(token, db)
    loyalty = get_or_create_loyalty(customer.id, customer.phone, db)
    loyalty.birthday = data.birthday
    db.commit()
    return {"message": "Đã cập nhật sinh nhật"}


# ─── Customer: Đổi điểm ──────────────────────────────────────────────────────

@router.post("/redeem/{reward_id}")
def redeem_reward(reward_id: int, token: str = "", db: Session = Depends(get_db)):
    """Khách: Đổi điểm lấy phần thưởng"""
    customer = get_customer_from_token(token, db)
    loyalty = get_or_create_loyalty(customer.id, customer.phone, db)

    reward = db.query(LoyaltyReward).filter(
        LoyaltyReward.id == reward_id, LoyaltyReward.is_active == True
    ).first()
    if not reward:
        raise HTTPException(status_code=404, detail="Phần thưởng không tồn tại hoặc đã hết")

    # Kiểm tra hạng
    if not tier_meets_requirement(loyalty.tier, reward.min_tier):
        raise HTTPException(status_code=403, detail=f"Phần thưởng này yêu cầu hạng {reward.min_tier.upper()} trở lên")

    # Kiểm tra đủ điểm
    if loyalty.points_balance < reward.points_required:
        raise HTTPException(status_code=400, detail=f"Không đủ điểm. Cần {reward.points_required}, hiện có {loyalty.points_balance}")

    # Kiểm tra còn hàng
    if reward.stock != -1 and reward.stock <= 0:
        raise HTTPException(status_code=400, detail="Phần thưởng đã hết")

    # Trừ điểm
    loyalty.points_balance -= reward.points_required
    loyalty.points_redeemed += reward.points_required
    if reward.stock != -1:
        reward.stock -= 1

    tx = LoyaltyTransaction(
        loyalty_id=loyalty.id,
        type="redeem",
        points=-reward.points_required,
        description=f"Đổi điểm: {reward.name}",
        reward_id=reward.id,
    )
    db.add(tx)
    db.commit()

    return {
        "message": f"✅ Đổi thành công! Bạn đã đổi {reward.points_required} điểm lấy: {reward.name}",
        "reward_name": reward.name,
        "reward_type": reward.reward_type,
        "reward_value": reward.reward_value,
        "points_remaining": loyalty.points_balance,
    }


# ─── Admin: Quản lý thành viên ────────────────────────────────────────────────

@router.get("/admin/members")
def list_members(db: Session = Depends(get_db)):
    """Admin: Danh sách tất cả thành viên loyalty"""
    members = db.query(CustomerLoyalty).join(Customer).all()
    return [{
        "id": m.id,
        "customer_id": m.customer_id,
        "full_name": m.customer.full_name,
        "phone": m.phone,
        "tier": m.tier,
        "points_balance": m.points_balance,
        "lifetime_points": m.lifetime_points,
        "points_redeemed": m.points_redeemed,
        "birthday": m.birthday,
        "joined_at": m.joined_at,
    } for m in members]


@router.get("/admin/members/{member_id}/transactions")
def get_member_transactions(member_id: int, db: Session = Depends(get_db)):
    """Admin: Lịch sử điểm của 1 thành viên"""
    loyalty = db.query(CustomerLoyalty).filter(CustomerLoyalty.id == member_id).first()
    if not loyalty:
        raise HTTPException(status_code=404, detail="Không tìm thấy thành viên")
    txs = (db.query(LoyaltyTransaction)
           .filter(LoyaltyTransaction.loyalty_id == member_id)
           .order_by(LoyaltyTransaction.created_at.desc()).all())
    return {
        "member": {
            "full_name": loyalty.customer.full_name,
            "phone": loyalty.phone,
            "tier": loyalty.tier,
            "points_balance": loyalty.points_balance,
        },
        "transactions": [{
            "id": t.id, "type": t.type, "points": t.points,
            "description": t.description, "created_at": t.created_at,
        } for t in txs]
    }


@router.get("/admin/dashboard")
def loyalty_dashboard(db: Session = Depends(get_db)):
    """Admin: Tổng quan thống kê loyalty"""
    total_members = db.query(CustomerLoyalty).count()
    total_points_issued = db.query(func.sum(LoyaltyTransaction.points)).filter(
        LoyaltyTransaction.points > 0).scalar() or 0
    total_points_redeemed = db.query(func.sum(LoyaltyTransaction.points)).filter(
        LoyaltyTransaction.points < 0).scalar() or 0

    tier_stats = {}
    for tier in ["bronze", "silver", "gold", "vip"]:
        tier_stats[tier] = db.query(CustomerLoyalty).filter(CustomerLoyalty.tier == tier).count()

    top_members = (db.query(CustomerLoyalty).join(Customer)
                   .order_by(CustomerLoyalty.lifetime_points.desc()).limit(5).all())

    return {
        "total_members": total_members,
        "total_points_issued": total_points_issued,
        "total_points_redeemed": abs(total_points_redeemed),
        "tier_stats": tier_stats,
        "top_members": [{
            "full_name": m.customer.full_name,
            "phone": m.phone,
            "tier": m.tier,
            "lifetime_points": m.lifetime_points,
        } for m in top_members],
    }


# ─── Internal: Tích điểm khi thanh toán ──────────────────────────────────────

def award_points_for_order(order_id: int, customer_phone: str, order_total: float, db: Session):
    """Gọi từ orders router khi đơn thanh toán xong"""
    import logging
    logger = logging.getLogger(__name__)

    logger.info(f"[Loyalty] Bắt đầu tích điểm: đơn #{order_id}, phone={customer_phone!r}, total={order_total}")

    if not customer_phone:
        logger.warning(f"[Loyalty] Bỏ qua đơn #{order_id}: customer_phone rỗng")
        return

    cfg = get_config(db)
    points = math.floor(order_total / cfg.spend_per_point)
    logger.info(f"[Loyalty] Tính điểm: {order_total} / {cfg.spend_per_point} = {points} điểm")

    if points <= 0:
        logger.warning(f"[Loyalty] Bỏ qua đơn #{order_id}: điểm tính được = 0")
        return

    customer = db.query(Customer).filter(Customer.phone == customer_phone).first()
    if not customer:
        logger.warning(f"[Loyalty] Bỏ qua đơn #{order_id}: không tìm thấy khách hàng với phone={customer_phone!r}")
        return  # Không có tài khoản → bỏ qua

    logger.info(f"[Loyalty] Tìm thấy khách hàng: {customer.full_name} (id={customer.id})")
    loyalty = get_or_create_loyalty(customer.id, customer_phone, db)

    # ✔ Kiểm tra tránh cộng điểm trùng: đơn này đã được cộng rồi thì bỏ qua
    already_awarded = db.query(LoyaltyTransaction).filter(
        LoyaltyTransaction.loyalty_id == loyalty.id,
        LoyaltyTransaction.order_id == order_id,
        LoyaltyTransaction.type == "earn",
    ).first()
    if already_awarded:
        logger.info(f"[Loyalty] Bỏ qua đơn #{order_id}: đã cộng điểm trước đó (tx_id={already_awarded.id})")
        return  # Đã cộng điểm cho đơn này rồi

    loyalty.points_balance += points
    loyalty.lifetime_points += points

    # Kiểm tra nâng hạng
    new_tier = compute_tier(loyalty.lifetime_points, cfg)
    old_tier = loyalty.tier
    loyalty.tier = new_tier

    tx = LoyaltyTransaction(
        loyalty_id=loyalty.id,
        type="earn",
        points=points,
        description=f"Tích điểm đơn hàng #{order_id} ({int(order_total):,}đ)",
        order_id=order_id,
    )
    db.add(tx)
    db.commit()

    if new_tier != old_tier:
        logger.info(f"[Loyalty] ✅ Cộng {points} điểm thành công cho {customer.full_name}. Nâng hạng: {old_tier} → {new_tier}")
    else:
        logger.info(f"[Loyalty] ✅ Cộng {points} điểm thành công cho {customer.full_name}. Hạng: {new_tier}. Số dư: {loyalty.points_balance}")

    return {
        "points_earned": points,
        "new_balance": loyalty.points_balance,
        "tier_upgraded": new_tier != old_tier,
        "new_tier": new_tier,
    }


# ─── Admin: Điều chỉnh thủ công ──────────────────────────────────────────────

class AdjustPointsRequest(BaseModel):
    points: int          # Dương = cộng, Âm = trừ
    reason: str = "Điều chỉnh thủ công bởi Admin"


class ChangeTierRequest(BaseModel):
    tier: str            # bronze | silver | gold | vip


@router.post("/admin/members/{member_id}/adjust-points")
def admin_adjust_points(member_id: int, data: AdjustPointsRequest, db: Session = Depends(get_db)):
    """Admin: Cộng hoặc trừ điểm thủ công cho thành viên"""
    loyalty = db.query(CustomerLoyalty).filter(CustomerLoyalty.id == member_id).first()
    if not loyalty:
        raise HTTPException(status_code=404, detail="Không tìm thấy thành viên")

    # Trừ điểm không được vượt quá số hiện có
    if data.points < 0 and loyalty.points_balance + data.points < 0:
        raise HTTPException(
            status_code=400,
            detail=f"Không thể trừ {abs(data.points)} điểm. Thành viên chỉ có {loyalty.points_balance} điểm"
        )

    loyalty.points_balance += data.points
    # Nếu cộng điểm → cộng luôn vào lifetime để tính hạng
    if data.points > 0:
        loyalty.lifetime_points += data.points
        # Tự động kiểm tra nâng hạng
        cfg = get_config(db)
        loyalty.tier = compute_tier(loyalty.lifetime_points, cfg)
    # Nếu trừ điểm → trừ vào points_redeemed để thống kê
    else:
        loyalty.points_redeemed += abs(data.points)

    tx_type = "bonus" if data.points > 0 else "redeem"
    tx = LoyaltyTransaction(
        loyalty_id=loyalty.id,
        type=tx_type,
        points=data.points,
        description=f"[Admin] {data.reason}",
    )
    db.add(tx)
    db.commit()
    db.refresh(loyalty)

    action = f"Cộng {data.points}" if data.points > 0 else f"Trừ {abs(data.points)}"
    return {
        "message": f"✅ {action} điểm thành công cho {loyalty.customer.full_name}",
        "new_balance": loyalty.points_balance,
        "new_tier": loyalty.tier,
    }


@router.put("/admin/members/{member_id}/tier")
def admin_change_tier(member_id: int, data: ChangeTierRequest, db: Session = Depends(get_db)):
    """Admin: Thay đổi hạng thành viên thủ công"""
    if data.tier not in TIER_ORDER:
        raise HTTPException(status_code=400, detail=f"Hạng không hợp lệ. Chọn: {', '.join(TIER_ORDER)}")

    loyalty = db.query(CustomerLoyalty).filter(CustomerLoyalty.id == member_id).first()
    if not loyalty:
        raise HTTPException(status_code=404, detail="Không tìm thấy thành viên")

    old_tier = loyalty.tier
    loyalty.tier = data.tier

    tx = LoyaltyTransaction(
        loyalty_id=loyalty.id,
        type="bonus",
        points=0,
        description=f"[Admin] Thay đổi hạng: {old_tier.upper()} → {data.tier.upper()}",
    )
    db.add(tx)
    db.commit()

    return {
        "message": f"✅ Đã chuyển hạng {loyalty.customer.full_name} từ {old_tier.upper()} lên {data.tier.upper()}",
        "new_tier": data.tier,
    }


@router.delete("/admin/members/{member_id}")
def admin_delete_member(member_id: int, db: Session = Depends(get_db)):
    """Admin: Xoá thẻ thành viên (xoá toàn bộ lịch sử điểm)"""
    loyalty = db.query(CustomerLoyalty).filter(CustomerLoyalty.id == member_id).first()
    if not loyalty:
        raise HTTPException(status_code=404, detail="Không tìm thấy thành viên")

    name = loyalty.customer.full_name
    # Xoá transactions trước (FK constraint)
    db.query(LoyaltyTransaction).filter(LoyaltyTransaction.loyalty_id == member_id).delete()
    db.delete(loyalty)
    db.commit()

    return {"message": f"✅ Đã xoá thẻ thành viên của {name}"}


"""
FastAPI Main Application — Hệ thống Quản lý Nhà hàng Thông minh
Khởi động: uvicorn main:app --reload --port 8000
"""
import os
import logging
from dotenv import load_dotenv
load_dotenv()

# Cấu hình logging để thấy log từ loyalty và các router
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from sqlalchemy.orm import Session

from models import Base, engine, get_db, Category, MenuItem, Table, TableStatus, Employee, EmployeeRole
from schemas import ChatMessage
from routers import menu, tables, orders, reservations, auth, stats, loyalty, employees, warehouse
import routers.inventory as inventory_router
from ai_agent import agent

# Create DB tables
Base.metadata.create_all(bind=engine)


def _ensure_warehouse_account():
    """Tạo tài khoản warehouse mặc định nếu chưa có"""
    from models import SessionLocal
    from routers.auth import hash_password
    db = SessionLocal()
    try:
        existing = db.query(Employee).filter(Employee.username == "warehouse").first()
        if not existing:
            wh = Employee(
                full_name="Quản Lý Kho",
                username="warehouse",
                password_hash=hash_password("warehouse123"),
                role=EmployeeRole.warehouse_manager,
                avatar_emoji="🏗️",
                is_active=True,
            )
            db.add(wh)
            db.commit()
            import logging
            logging.info("✅ Tạo tài khoản warehouse mặc định: warehouse / warehouse123")
    finally:
        db.close()


_ensure_warehouse_account()

app = FastAPI(
    title="🍽️ Smart Restaurant Management System",
    description="API quản lý nhà hàng thông minh với AI Agent",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# UTF-8 charset middleware — fix Vietnamese text encoding in browser
class UTF8CharsetMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        ct = response.headers.get("content-type", "")
        if "text/html" in ct and "charset" not in ct:
            response.headers["content-type"] = "text/html; charset=utf-8"
        elif "application/json" in ct and "charset" not in ct:
            response.headers["content-type"] = "application/json; charset=utf-8"
        return response

app.add_middleware(UTF8CharsetMiddleware)

# Include routers
app.include_router(auth.router)
app.include_router(menu.router)
app.include_router(tables.router)
app.include_router(orders.router)
app.include_router(reservations.router)
app.include_router(stats.router)
app.include_router(loyalty.router)
app.include_router(employees.router)
app.include_router(inventory_router.router)
app.include_router(warehouse.router)

# ─── Serve frontend static files ─────────────────────────────────────────────
import os as _os
_frontend_path = _os.path.join(_os.path.dirname(__file__), "..", "frontend")
if _os.path.exists(_frontend_path):
    app.mount("/app", StaticFiles(directory=_frontend_path, html=True), name="frontend")

    @app.get("/")
    def root():
        return FileResponse(_os.path.join(_frontend_path, "index.html"))


# ─── AI Agent endpoint ──────────────────────────────────────────────────────
@app.post("/ai/chat")
def ai_chat(data: ChatMessage, db: Session = Depends(get_db)):
    response = agent.chat(data.message, data.session_id or "default", db)
    return {"response": response, "session_id": data.session_id}


@app.delete("/ai/session/{session_id}")
def clear_chat_session(session_id: str):
    agent.clear_session(session_id)
    return {"message": "Đã xóa lịch sử hội thoại"}


# ─── Health check ──────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok", "message": "Restaurant API is running 🚀"}


# ─── Seed data ─────────────────────────────────────────────────────────────
@app.post("/admin/seed", tags=["admin"])
def seed_data(db: Session = Depends(get_db)):
    """Tạo dữ liệu mẫu cho hệ thống"""
    # Check if already seeded
    if db.query(Category).count() > 0:
        return {"message": "Dữ liệu đã tồn tại"}

    # Categories
    cats = [
        Category(name="Khai Vị", description="Các món khai vị ngon miệng", image_url="🥗"),
        Category(name="Món Chính", description="Món chính đặc sắc", image_url="🍖"),
        Category(name="Lẩu & Nướng", description="Lẩu các loại và đồ nướng", image_url="🍲"),
        Category(name="Cơm & Bún", description="Cơm, bún, phở", image_url="🍜"),
        Category(name="Tráng Miệng", description="Món tráng miệng ngọt ngào", image_url="🍮"),
        Category(name="Đồ Uống", description="Nước giải khát các loại", image_url="🥤"),
    ]
    db.add_all(cats)
    db.flush()

    # Menu items
    items = [
        # Khai vị
        MenuItem(category_id=cats[0].id, name="Gỏi Cuốn Tôm Thịt", description="Gỏi cuốn tươi với tôm, thịt heo, rau thơm và nước chấm đặc biệt", price=65000, tags="seafood,fresh,popular", image_url="🥗"),
        MenuItem(category_id=cats[0].id, name="Chả Giò Rế", description="Chả giò giòn rụm với nhân tôm thịt và rau củ", price=75000, tags="fried,popular", image_url="🥟"),
        MenuItem(category_id=cats[0].id, name="Salad Trái Cây", description="Salad trái cây nhiệt đới tươi mát", price=55000, tags="vegetarian,fresh,healthy", image_url="🍱"),
        MenuItem(category_id=cats[0].id, name="Súp Bí Đỏ", description="Súp bí đỏ kem mịn, ấm lòng", price=45000, tags="vegetarian,soup,healthy", image_url="🥣"),

        # Món chính
        MenuItem(category_id=cats[1].id, name="Bò Nướng Lá Lốt", description="Thịt bò tươi cuốn lá lốt nướng than hoa thơm ngon", price=185000, tags="beef,grilled,bestseller,spicy", image_url="🥩"),
        MenuItem(category_id=cats[1].id, name="Cá Hồi Áp Chảo", description="Cá hồi Na Uy áp chảo với sốt chanh dây", price=225000, tags="seafood,grilled,premium", image_url="🐟"),
        MenuItem(category_id=cats[1].id, name="Gà Nướng Mật Ong", description="Gà ta nướng mật ong và tỏi, da giòn vàng ươm", price=165000, tags="chicken,grilled,bestseller", image_url="🍗"),
        MenuItem(category_id=cats[1].id, name="Tôm Hùm Hấp", description="Tôm hùm baby hấp gừng sả, chấm bơ tỏi", price=350000, tags="seafood,steam,premium", image_url="🦞"),
        MenuItem(category_id=cats[1].id, name="Sườn Heo Rim Mắm", description="Sườn non rim mắm tỏi ớt, đậm đà", price=145000, tags="pork,braised,spicy", image_url="🍖"),

        # Lẩu & Nướng
        MenuItem(category_id=cats[2].id, name="Lẩu Thái Hải Sản", description="Lẩu Thái chua cay với hải sản tươi, rau các loại", price=320000, tags="seafood,spicy,hotpot,popular", image_url="🍲"),
        MenuItem(category_id=cats[2].id, name="Lẩu Bò Nhúng Dấm", description="Lẩu bò nhúng giấm với rau và bún tươi", price=285000, tags="beef,hotpot", image_url="🥘"),
        MenuItem(category_id=cats[2].id, name="Lẩu Nấm Chay", description="Lẩu nấm chay thanh mát với 6 loại nấm", price=245000, tags="vegetarian,hotpot,healthy", image_url="🍄"),

        # Cơm & Bún
        MenuItem(category_id=cats[3].id, name="Phở Bò Đặc Biệt", description="Phở bò truyền thống với nước dùng hầm 12 tiếng", price=95000, tags="beef,soup,classic,bestseller", image_url="🍜"),
        MenuItem(category_id=cats[3].id, name="Bún Bò Huế", description="Bún bò Huế cay đặc trưng miền Trung", price=85000, tags="beef,soup,spicy", image_url="🍜"),
        MenuItem(category_id=cats[3].id, name="Cơm Tấm Sườn Bì", description="Cơm tấm sườn bì chả trứng, mắm đặc biệt", price=85000, tags="pork,rice,bestseller,popular", image_url="🍛"),
        MenuItem(category_id=cats[3].id, name="Bún Chả Hà Nội", description="Bún chả nướng than kiểu Hà Nội", price=89000, tags="pork,grilled,popular", image_url="🍱"),

        # Tráng miệng
        MenuItem(category_id=cats[4].id, name="Bánh Flan Caramel", description="Bánh flan mềm mịn với caramel đắng ngọt", price=45000, tags="dessert,sweet,popular", image_url="🍮"),
        MenuItem(category_id=cats[4].id, name="Chè Ba Màu", description="Chè ba màu thập cẩm, mát lạnh", price=40000, tags="dessert,sweet,cold", image_url="🍧"),
        MenuItem(category_id=cats[4].id, name="Kem Dừa Trái Dừa", description="Kem dừa thơm béo phục vụ trong trái dừa tươi", price=65000, tags="dessert,cold,coconut", image_url="🍦"),

        # Đồ uống
        MenuItem(category_id=cats[5].id, name="Nước Ép Dưa Hấu", description="Nước ép dưa hấu tươi mát, không đường", price=45000, tags="drink,fresh,healthy,cold", image_url="🍹"),
        MenuItem(category_id=cats[5].id, name="Cà Phê Sữa Đá", description="Cà phê phin Việt với sữa đặc đá", price=35000, tags="drink,coffee,hot", image_url="☕"),
        MenuItem(category_id=cats[5].id, name="Trà Đào Cam Sả", description="Trà đào thơm với cam và sả tươi", price=50000, tags="drink,tea,cold,sweet", image_url="🍵"),
        MenuItem(category_id=cats[5].id, name="Bia Heineken (Lon)", description="Bia Heineken 330ml", price=30000, tags="drink,beer,cold,alcohol", image_url="🍺"),
        MenuItem(category_id=cats[5].id, name="Nước Suối Đóng Chai", description="Nước suối Lavie 500ml", price=15000, tags="drink,water", image_url="💧"),
    ]
    db.add_all(items)

    # Tables
    table_data = [
        Table(number=1, capacity=2, location="indoor"),
        Table(number=2, capacity=2, location="indoor"),
        Table(number=3, capacity=4, location="indoor"),
        Table(number=4, capacity=4, location="indoor"),
        Table(number=5, capacity=4, location="indoor"),
        Table(number=6, capacity=6, location="indoor"),
        Table(number=7, capacity=6, location="outdoor"),
        Table(number=8, capacity=8, location="outdoor"),
        Table(number=9, capacity=8, location="outdoor"),
        Table(number=10, capacity=10, location="vip"),
        Table(number=11, capacity=10, location="vip"),
        Table(number=12, capacity=12, location="vip"),
    ]
    db.add_all(table_data)
    db.commit()

    return {"message": "✅ Seed data thành công!", "categories": len(cats), "items": len(items), "tables": len(table_data)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

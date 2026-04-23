"""
Database initialization script - Khởi tạo database với dữ liệu mẫu
Chạy: python init_db.py
"""

from backend.models import Base, engine, get_db
from backend.models import User, Admin, Category, MenuItem, Table, TableStatus
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import os
from datetime import datetime

# Setup password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def init_db():
    """Tạo database và insert dữ liệu mẫu"""
    
    # Create all tables
    print("📝 Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created!")
    
    # Get database session
    db = next(get_db())
    
    try:
        # Check if admin already exists
        admin = db.query(Admin).filter(Admin.username == "admin").first()
        if admin:
            print("⚠️  Admin user already exists. Skipping seeding...")
            return
        
        print("\n📥 Seeding data...")
        
        # Create admin user
        admin = Admin(
            username="admin",
            password_hash=hash_password("admin123"),
            email="admin@goldenlotus.com",
            name="Quản Trị Viên",
            is_active=True,
            created_at=datetime.utcnow()
        )
        db.add(admin)
        print("✅ Created admin user: admin/admin123")
        
        # Create sample customer
        customer = User(
            email="customer@example.com",
            password_hash=hash_password("password123"),
            phone="0123456789",
            full_name="Khách Hàng Mẫu",
            is_active=True,
            created_at=datetime.utcnow()
        )
        db.add(customer)
        print("✅ Created sample customer: customer@example.com/password123")
        
        # Create categories
        categories = [
            Category(name="🍜 Mì & Cơm", description="Các món mì và cơm ngon", order=1),
            Category(name="🥢 Món Chiên", description="Thực phẩm chiên giòn", order=2),
            Category(name="🍲 Súp & Canh", description="Các loại súp và canh nóng", order=3),
            Category(name="🥗 Salad & Rau", description="Salad tươi và rau sốt", order=4),
            Category(name="🍰 Tráng Miệng", description="Bánh và tráng miệng", order=5),
            Category(name="🥤 Nước & Đồ Uống", description="Nước uống mát lạnh", order=6),
        ]
        
        for cat in categories:
            db.add(cat)
        
        db.flush()  # Flush to get IDs
        print(f"✅ Created {len(categories)} categories")
        
        # Create menu items
        menu_items = [
            # Mì & Cơm (Category 1)
            MenuItem(
                category_id=categories[0].id,
                name="Phở Bò",
                description="Phở bò truyền thống với nước dùng thơm lừng",
                price=45000,
                image_url="/images/pho-bo.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[0].id,
                name="Bún Chả",
                description="Bún chả Hà Nội với thịt nướng và giò",
                price=50000,
                image_url="/images/bun-cha.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[0].id,
                name="Cơm Tấm Gà",
                description="Cơm tấm nức cơm với gà nướng",
                price=55000,
                image_url="/images/com-tam-ga.jpg",
                is_available=True
            ),
            
            # Món Chiên (Category 2)
            MenuItem(
                category_id=categories[1].id,
                name="Gà Rán Giòn",
                description="Gà rán giòn vàng ưu, sốt bơ tỏi",
                price=75000,
                image_url="/images/ga-ran.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[1].id,
                name="Tôm Chiên Mực",
                description="Tôm và mực chiên vàng giòn",
                price=85000,
                image_url="/images/tom-chien.jpg",
                is_available=True
            ),
            
            # Súp & Canh (Category 3)
            MenuItem(
                category_id=categories[2].id,
                name="Canh Chua Cá",
                description="Canh chua cá ngon với cà chua tươi",
                price=60000,
                image_url="/images/canh-chua-ca.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[2].id,
                name="Súp Cua",
                description="Súp cua thơm ngon, nóng hổi",
                price=70000,
                image_url="/images/sup-cua.jpg",
                is_available=True
            ),
            
            # Salad (Category 4)
            MenuItem(
                category_id=categories[3].id,
                name="Salad Gà",
                description="Salad gà tươi với nước sốt đặc biệt",
                price=55000,
                image_url="/images/salad-ga.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[3].id,
                name="Gỏi Cuốn",
                description="Gỏi cuốn tôm thịt cuốn bánh tráng",
                price=45000,
                image_url="/images/goi-cuon.jpg",
                is_available=True
            ),
            
            # Tráng Miệng (Category 5)
            MenuItem(
                category_id=categories[4].id,
                name="Bánh Flan",
                description="Bánh flan trứng mềm mịn",
                price=25000,
                image_url="/images/banh-flan.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[4].id,
                name="Chè Ba Màu",
                description="Chè ba màu mát lạnh và ngon",
                price=30000,
                image_url="/images/che-ba-mau.jpg",
                is_available=True
            ),
            
            # Nước uống (Category 6)
            MenuItem(
                category_id=categories[5].id,
                name="Nước Mía Chanh",
                description="Nước mía chanh tươi ngon",
                price=20000,
                image_url="/images/nuoc-mia.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[5].id,
                name="Cà Phê Đen",
                description="Cà phê đen đậm đà",
                price=25000,
                image_url="/images/cafe-den.jpg",
                is_available=True
            ),
            MenuItem(
                category_id=categories[5].id,
                name="Trà Đá",
                description="Trà đá mát lạnh",
                price=15000,
                image_url="/images/tra-da.jpg",
                is_available=True
            ),
        ]
        
        for item in menu_items:
            db.add(item)
        
        db.flush()
        print(f"✅ Created {len(menu_items)} menu items")
        
        # Create tables
        tables = []
        for i in range(1, 13):
            table = Table(
                table_number=i,
                capacity=4,
                status=TableStatus.AVAILABLE,
                location=f"Khu {(i-1)//4 + 1}",
                is_active=True
            )
            tables.append(table)
            db.add(table)
        
        db.flush()
        print(f"✅ Created {len(tables)} tables")
        
        # Commit all changes
        db.commit()
        print("\n✅ Database initialization completed successfully!")
        print("\n📌 Default Credentials:")
        print("   Admin: admin / admin123")
        print("   Customer: customer@example.com / password123")
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ Error during initialization: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    init_db()

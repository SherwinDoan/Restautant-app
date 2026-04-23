"""
Seed script - Khởi tạo nguyên liệu và công thức cho hệ thống KDS
Chạy: python seed_ingredients.py
"""

from models import SessionLocal, Ingredient, MenuItemIngredient, MenuItem
import sys

def seed_ingredients():
    """Tạo nguyên liệu và công thức"""
    db = SessionLocal()
    
    try:
        # Kiểm tra xem đã có ingredient nào chưa
        existing_count = db.query(Ingredient).count()
        if existing_count > 0:
            print(f"⚠️  Database đã có {existing_count} nguyên liệu. Bỏ qua việc tạo mới.")
            # Nhưng vẫn kiểm tra menu_item_ingredients
            links_count = db.query(MenuItemIngredient).count()
            if links_count == 0:
                print("Tạo công thức...")
                seed_recipes(db)
            return
        
        print("📥 Tạo nguyên liệu...")
        
        # Tạo nguyên liệu
        ingredients = [
            # Cơm & Mì
            Ingredient(name="Cơm tấm", unit="kg", quantity=50.0, low_stock_threshold=10.0, description="Cơm tấm nguyên chất"),
            Ingredient(name="Mỳ tươi", unit="kg", quantity=30.0, low_stock_threshold=5.0, description="Mỳ tươi chất lượng cao"),
            
            # Thịt
            Ingredient(name="Gà nướng", unit="kg", quantity=25.0, low_stock_threshold=5.0, description="Gà ta nướng thơm"),
            Ingredient(name="Gà rán", unit="kg", quantity=20.0, low_stock_threshold=5.0, description="Gà rán giòn"),
            Ingredient(name="Thịt heo", unit="kg", quantity=30.0, low_stock_threshold=10.0, description="Thịt heo sạch"),
            
            # Hải sản
            Ingredient(name="Tôm sạch", unit="kg", quantity=15.0, low_stock_threshold=5.0, description="Tôm tươi sạch"),
            Ingredient(name="Mực tươi", unit="kg", quantity=12.0, low_stock_threshold=3.0, description="Mực tươi sạch"),
            Ingredient(name="Cá tươi", unit="kg", quantity=20.0, low_stock_threshold=5.0, description="Cá tươi nước ngọt"),
            Ingredient(name="Cua biển", unit="kg", quantity=10.0, low_stock_threshold=2.0, description="Cua biển sạch"),
            
            # Rau & Gia vị
            Ingredient(name="Hành khô", unit="kg", quantity=10.0, low_stock_threshold=2.0, description="Hành khô chất lượng"),
            Ingredient(name="Tỏi", unit="kg", quantity=8.0, low_stock_threshold=2.0, description="Tỏi tươi"),
            Ingredient(name="Cà chua", unit="kg", quantity=25.0, low_stock_threshold=5.0, description="Cà chua tươi"),
            Ingredient(name="Rau sạch", unit="kg", quantity=40.0, low_stock_threshold=10.0, description="Rau sạch hỗn hợp"),
            Ingredient(name="Bơ", unit="kg", quantity=5.0, low_stock_threshold=1.0, description="Bơ nguyên chất"),
            Ingredient(name="Nước mắm", unit="lít", quantity=20.0, low_stock_threshold=5.0, description="Nước mắm chất lượng"),
            
            # Bánh & Carbs
            Ingredient(name="Bánh tráng", unit="gói", quantity=50.0, low_stock_threshold=10.0, description="Bánh tráng nước"),
            Ingredient(name="Bánh mì", unit="cái", quantity=100.0, low_stock_threshold=20.0, description="Bánh mì tươi"),
            
            # Đồ uống
            Ingredient(name="Cà phê", unit="kg", quantity=5.0, low_stock_threshold=1.0, description="Cà phê nguyên chất"),
            Ingredient(name="Trà", unit="kg", quantity=2.0, low_stock_threshold=0.5, description="Trà nguyên chất"),
            Ingredient(name="Mía", unit="cái", quantity=50.0, low_stock_threshold=10.0, description="Mía tươi"),
            Ingredient(name="Chanh", unit="kg", quantity=10.0, low_stock_threshold=2.0, description="Chanh tươi"),
            
            # Tráng miệng
            Ingredient(name="Trứng", unit="quả", quantity=200.0, low_stock_threshold=50.0, description="Trứng gà tươi"),
            Ingredient(name="Sữa đặc", unit="hộp", quantity=20.0, low_stock_threshold=5.0, description="Sữa đặc có đường"),
            Ingredient(name="Đường", unit="kg", quantity=10.0, low_stock_threshold=2.0, description="Đường trắng"),
        ]
        
        for ing in ingredients:
            db.add(ing)
        
        db.commit()
        print(f"✅ Tạo {len(ingredients)} nguyên liệu")
        
        # Tạo công thức
        seed_recipes(db)
        
        print("\n✅ Seed dữ liệu thành công!")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Lỗi: {e}")
        raise
    finally:
        db.close()


def seed_recipes(db):
    """Tạo công thức (MenuItemIngredient)"""
    print("📥 Tạo công thức...")
    
    # Lấy tất cả ingredients và menu items
    ingredients = {ing.name: ing for ing in db.query(Ingredient).all()}
    menu_items = {item.name: item for item in db.query(MenuItem).all()}
    
    if not ingredients or not menu_items:
        print("⚠️  Không có nguyên liệu hoặc món ăn để tạo công thức")
        return
    
    # Công thức
    recipes = {
        "Phở Gà": [("Mỳ tươi", 0.2), ("Gà nướng", 0.15), ("Rau sạch", 0.1), ("Nước mắm", 0.05)],
        "Cơm Tấm Gà": [("Cơm tấm", 0.3), ("Gà nướng", 0.2), ("Hành khô", 0.02), ("Cà chua", 0.1)],
        "Gà Rán Giòn": [("Gà rán", 0.35), ("Bơ", 0.02), ("Tỏi", 0.01)],
        "Tôm Chiên Mực": [("Tôm sạch", 0.2), ("Mực tươi", 0.2), ("Rau sạch", 0.05)],
        "Canh Chua Cá": [("Cá tươi", 0.25), ("Cà chua", 0.15), ("Rau sạch", 0.1), ("Nước mắm", 0.05)],
        "Súp Cua": [("Cua biển", 0.15), ("Sữa đặc", 0.1), ("Rau sạch", 0.05)],
        "Salad Gà": [("Gà nướng", 0.2), ("Rau sạch", 0.2), ("Nước mắm", 0.05)],
        "Gỏi Cuốn": [("Tôm sạch", 0.1), ("Thịt heo", 0.1), ("Bánh tráng", 0.05), ("Rau sạch", 0.1)],
        "Bánh Flan": [("Trứng", 4), ("Sữa đặc", 0.15), ("Đường", 0.1)],
        "Chè Ba Màu": [("Đường", 0.1), ("Sữa đặc", 0.1), ("Rau sạch", 0.05)],
        "Nước Mía Chanh": [("Mía", 1.0), ("Chanh", 0.1)],
        "Cà Phê Đen": [("Cà phê", 0.02)],
        "Trà Đá": [("Trà", 0.01), ("Đường", 0.02)],
    }
    
    added_count = 0
    for menu_name, recipe in recipes.items():
        menu_item = menu_items.get(menu_name)
        if not menu_item:
            print(f"  ⚠️  Không tìm thấy món '{menu_name}'")
            continue
        
        for ing_name, qty in recipe:
            ingredient = ingredients.get(ing_name)
            if not ingredient:
                print(f"  ⚠️  Không tìm thấy nguyên liệu '{ing_name}'")
                continue
            
            # Kiểm tra xem đã có link này chưa
            existing = db.query(MenuItemIngredient).filter(
                MenuItemIngredient.menu_item_id == menu_item.id,
                MenuItemIngredient.ingredient_id == ingredient.id
            ).first()
            
            if not existing:
                link = MenuItemIngredient(
                    menu_item_id=menu_item.id,
                    ingredient_id=ingredient.id,
                    quantity_needed=qty
                )
                db.add(link)
                added_count += 1
    
    db.commit()
    print(f"✅ Tạo {added_count} công thức")


if __name__ == "__main__":
    seed_ingredients()

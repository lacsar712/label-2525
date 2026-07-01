"""
Database seeding module - runs on application startup
"""
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from .models.user import User, UserRole, UserStatus
from .models.warehouse import Warehouse, WarehouseStatus
from .models.category import Category, CategoryStatus
from .models.product import Product, ProductStatus
from .utils import logger

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed_database(db: Session):
    """Seed initial data if database is empty"""
    
    # Check if admin user exists
    admin = db.query(User).filter(User.username == "admin").first()
    if admin:
        logger.info("Database already seeded, skipping...")
        return
    
    logger.info("Seeding database with initial data...")
    
    # 1. Create admin user (password: 123456)
    admin_user = User(
        username="admin",
        password=pwd_context.hash("123456"),
        nickname="超级管理员",
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE
    )
    db.add(admin_user)
    
    # 2. Create warehouses
    warehouse1 = Warehouse(
        name="主仓库",
        code="WH001",
        address="上海市浦东新区张江高科园区",
        manager="张三",
        phone="13800138000",
        status=WarehouseStatus.ACTIVE
    )
    warehouse2 = Warehouse(
        name="分仓库",
        code="WH002",
        address="北京市海淀区中关村软件园",
        manager="李四",
        phone="13900139000",
        status=WarehouseStatus.ACTIVE
    )
    db.add(warehouse1)
    db.add(warehouse2)
    
    # 3. Create categories
    cat_elec = Category(name="电子产品", sort=1, status=CategoryStatus.ACTIVE)
    cat_office = Category(name="办公用品", sort=2, status=CategoryStatus.ACTIVE)
    db.add(cat_elec)
    db.add(cat_office)
    
    db.flush()  # Get IDs
    
    # 4. Create products
    products = [
        Product(
            name="iPhone 15 Pro",
            code="P001",
            category_id=cat_elec.id,
            unit="台",
            price=8999.00,
            min_stock=10,
            max_stock=100,
            status=ProductStatus.ACTIVE
        ),
        Product(
            name="MacBook Pro M3",
            code="P002",
            category_id=cat_elec.id,
            unit="台",
            price=14999.00,
            min_stock=5,
            max_stock=50,
            status=ProductStatus.ACTIVE
        ),
        Product(
            name="A4打印纸",
            code="P003",
            category_id=cat_office.id,
            unit="箱",
            price=120.00,
            min_stock=20,
            max_stock=200,
            status=ProductStatus.ACTIVE
        )
    ]
    for p in products:
        db.add(p)
    
    db.commit()
    logger.info("Database seeding completed!")

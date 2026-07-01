from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import Optional
from ..database import get_db
from ..models.product import Product, ProductStatus
from ..models.category import Category
from ..models.user import User
from ..schemas.product import ProductCreate, ProductUpdate
from ..utils import get_current_user, require_roles, success, error, page_response, logger

router = APIRouter(prefix="/api/products", tags=["商品管理"])


@router.get("")
async def get_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    category_id: Optional[int] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取商品列表"""
    query = db.query(Product).options(joinedload(Product.category))
    
    if keyword:
        query = query.filter(
            or_(
                Product.name.like(f"%{keyword}%"),
                Product.code.like(f"%{keyword}%"),
                Product.spec.like(f"%{keyword}%")
            )
        )
    
    if category_id:
        query = query.filter(Product.category_id == category_id)
    
    if status:
        query = query.filter(Product.status == status)
    
    total = query.count()
    products = query.order_by(Product.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    data = [{
        "id": p.id,
        "name": p.name,
        "code": p.code,
        "category_id": p.category_id,
        "category_name": p.category.name if p.category else None,
        "unit": p.unit,
        "spec": p.spec,
        "price": float(p.price) if p.price else 0,
        "min_stock": p.min_stock,
        "max_stock": p.max_stock,
        "status": p.status.value,
        "remark": p.remark,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None
    } for p in products]
    
    return page_response(data, total, page, page_size)


@router.get("/all")
async def get_all_products(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取所有启用的商品（用于下拉选择）"""
    products = db.query(Product).filter(Product.status == ProductStatus.ACTIVE).all()
    
    data = [{
        "id": p.id,
        "name": p.name,
        "code": p.code,
        "unit": p.unit,
        "price": float(p.price) if p.price else 0
    } for p in products]
    
    return success(data)


@router.get("/{product_id}")
async def get_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取商品详情"""
    product = db.query(Product).options(joinedload(Product.category)).filter(Product.id == product_id).first()
    if not product:
        return error("商品不存在", 404)
    
    return success({
        "id": product.id,
        "name": product.name,
        "code": product.code,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else None,
        "unit": product.unit,
        "spec": product.spec,
        "price": float(product.price) if product.price else 0,
        "min_stock": product.min_stock,
        "max_stock": product.max_stock,
        "status": product.status.value,
        "remark": product.remark,
        "created_at": product.created_at.isoformat() if product.created_at else None,
        "updated_at": product.updated_at.isoformat() if product.updated_at else None
    })


@router.post("")
async def create_product(
    request: ProductCreate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """创建商品"""
    existing = db.query(Product).filter(Product.code == request.code).first()
    if existing:
        return error("商品编码已存在")
    
    if request.category_id:
        category = db.query(Category).filter(Category.id == request.category_id).first()
        if not category:
            return error("分类不存在")
    
    product = Product(
        name=request.name,
        code=request.code,
        category_id=request.category_id,
        unit=request.unit or "个",
        spec=request.spec,
        price=request.price or 0,
        min_stock=request.min_stock or 0,
        max_stock=request.max_stock or 9999,
        remark=request.remark,
        status=ProductStatus.ACTIVE
    )
    
    try:
        db.add(product)
        db.commit()
        db.refresh(product)
        
        logger.info(f"用户 {current_user.username} 创建商品: {product.name}")
        
        return success({
            "id": product.id,
            "name": product.name,
            "code": product.code
        }, "创建成功")
    except Exception as e:
        db.rollback()
        logger.error(f"创建商品失败: {e}")
        return error("创建商品失败，请重试")


@router.put("/{product_id}")
async def update_product(
    product_id: int,
    request: ProductUpdate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """更新商品"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return error("商品不存在", 404)
    
    if request.category_id is not None:
        if request.category_id:
            category = db.query(Category).filter(Category.id == request.category_id).first()
            if not category:
                return error("分类不存在")
        product.category_id = request.category_id
    
    if request.name is not None:
        product.name = request.name
    if request.unit is not None:
        product.unit = request.unit
    if request.spec is not None:
        product.spec = request.spec
    if request.price is not None:
        product.price = request.price
    if request.min_stock is not None:
        product.min_stock = request.min_stock
    if request.max_stock is not None:
        product.max_stock = request.max_stock
    if request.status is not None:
        product.status = ProductStatus(request.status)
    if request.remark is not None:
        product.remark = request.remark
    
    try:
        db.commit()
        
        logger.info(f"用户 {current_user.username} 更新商品: {product.name}")
        
        return success(None, "更新成功")
    except Exception as e:
        db.rollback()
        logger.error(f"更新商品失败: {e}")
        return error("更新商品失败，请重试")


@router.delete("/{product_id}")
async def delete_product(
    product_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """删除商品"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return error("商品不存在", 404)
    
    # 检查是否有库存记录
    from ..models.inventory import Inventory
    inventory_count = db.query(Inventory).filter(Inventory.product_id == product_id).count()
    if inventory_count > 0:
        return error(f"该商品有 {inventory_count} 条库存记录，无法删除")
    
    try:
        db.delete(product)
        db.commit()
        
        logger.info(f"用户 {current_user.username} 删除商品: {product.name}")
        
        return success(None, "删除成功")
    except Exception as e:
        db.rollback()
        logger.error(f"删除商品失败: {e}")
        return error("删除商品失败，请重试")

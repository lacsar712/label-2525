from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import Optional
from ..database import get_db
from ..models.inventory import Inventory
from ..models.warehouse import Warehouse
from ..models.product import Product
from ..models.user import User
from ..utils import get_current_user, success, error, page_response, logger

router = APIRouter(prefix="/api/inventory", tags=["库存管理"])


@router.get("")
async def get_inventory(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    warehouse_id: Optional[int] = None,
    warning_type: Optional[str] = None,  # low: 低于最低库存, high: 高于最高库存
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取库存列表"""
    query = db.query(Inventory).options(
        joinedload(Inventory.warehouse),
        joinedload(Inventory.product)
    )
    
    if warehouse_id:
        query = query.filter(Inventory.warehouse_id == warehouse_id)
    
    if keyword:
        query = query.join(Product).filter(
            or_(
                Product.name.like(f"%{keyword}%"),
                Product.code.like(f"%{keyword}%")
            )
        )
    
    # 获取所有记录用于过滤预警
    all_records = query.all()
    
    # 根据预警类型过滤
    if warning_type:
        if warning_type == "low":
            all_records = [r for r in all_records if r.quantity < r.product.min_stock]
        elif warning_type == "high":
            all_records = [r for r in all_records if r.quantity > r.product.max_stock]
    
    total = len(all_records)
    
    # 分页
    start = (page - 1) * page_size
    end = start + page_size
    records = all_records[start:end]
    
    data = [{
        "id": inv.id,
        "warehouse_id": inv.warehouse_id,
        "warehouse_name": inv.warehouse.name if inv.warehouse else None,
        "product_id": inv.product_id,
        "product_name": inv.product.name if inv.product else None,
        "product_code": inv.product.code if inv.product else None,
        "product_unit": inv.product.unit if inv.product else None,
        "quantity": inv.quantity,
        "location": inv.location,
        "min_stock": inv.product.min_stock if inv.product else 0,
        "max_stock": inv.product.max_stock if inv.product else 9999,
        "updated_at": inv.updated_at.isoformat() if inv.updated_at else None
    } for inv in records]
    
    return page_response(data, total, page, page_size)


@router.get("/warnings")
async def get_inventory_warnings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取库存预警列表"""
    inventories = db.query(Inventory).options(
        joinedload(Inventory.warehouse),
        joinedload(Inventory.product)
    ).all()
    
    warnings = []
    for inv in inventories:
        if inv.product:
            if inv.quantity < inv.product.min_stock:
                warnings.append({
                    "id": inv.id,
                    "warehouse_name": inv.warehouse.name if inv.warehouse else None,
                    "product_name": inv.product.name,
                    "product_code": inv.product.code,
                    "quantity": inv.quantity,
                    "min_stock": inv.product.min_stock,
                    "max_stock": inv.product.max_stock,
                    "warning_type": "low",
                    "warning_text": "库存不足"
                })
            elif inv.quantity > inv.product.max_stock:
                warnings.append({
                    "id": inv.id,
                    "warehouse_name": inv.warehouse.name if inv.warehouse else None,
                    "product_name": inv.product.name,
                    "product_code": inv.product.code,
                    "quantity": inv.quantity,
                    "min_stock": inv.product.min_stock,
                    "max_stock": inv.product.max_stock,
                    "warning_type": "high",
                    "warning_text": "库存积压"
                })
    
    return success(warnings)


@router.get("/by-warehouse/{warehouse_id}")
async def get_inventory_by_warehouse(
    warehouse_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取指定仓库的库存"""
    inventories = db.query(Inventory).options(
        joinedload(Inventory.product)
    ).filter(Inventory.warehouse_id == warehouse_id).all()
    
    data = [{
        "id": inv.id,
        "product_id": inv.product_id,
        "product_name": inv.product.name if inv.product else None,
        "product_code": inv.product.code if inv.product else None,
        "product_unit": inv.product.unit if inv.product else None,
        "quantity": inv.quantity,
        "location": inv.location
    } for inv in inventories]
    
    return success(data)


@router.put("/{inventory_id}/location")
async def update_inventory_location(
    inventory_id: int,
    location: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新库位"""
    inventory = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not inventory:
        return error("库存记录不存在", 404)
    
    try:
        inventory.location = location
        db.commit()
        
        logger.info(f"用户 {current_user.username} 更新库位: {inventory_id} -> {location}")
        
        return success(None, "更新成功")
    except Exception as e:
        db.rollback()
        logger.error(f"更新库位失败: {e}")
        return error("更新库位失败，请重试")

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional
from ..database import get_db
from ..models.warehouse import Warehouse, WarehouseStatus
from ..models.user import User
from ..schemas.warehouse import WarehouseCreate, WarehouseUpdate
from ..utils import get_current_user, require_roles, success, error, page_response, logger

router = APIRouter(prefix="/api/warehouses", tags=["仓库管理"])


@router.get("")
async def get_warehouses(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取仓库列表"""
    query = db.query(Warehouse)
    
    if keyword:
        query = query.filter(
            or_(
                Warehouse.name.like(f"%{keyword}%"),
                Warehouse.code.like(f"%{keyword}%"),
                Warehouse.address.like(f"%{keyword}%")
            )
        )
    
    if status:
        query = query.filter(Warehouse.status == status)
    
    total = query.count()
    warehouses = query.order_by(Warehouse.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    data = [{
        "id": w.id,
        "name": w.name,
        "code": w.code,
        "address": w.address,
        "manager": w.manager,
        "phone": w.phone,
        "capacity": w.capacity,
        "status": w.status.value,
        "remark": w.remark,
        "created_at": w.created_at.isoformat() if w.created_at else None,
        "updated_at": w.updated_at.isoformat() if w.updated_at else None
    } for w in warehouses]
    
    return page_response(data, total, page, page_size)


@router.get("/all")
async def get_all_warehouses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取所有启用的仓库（用于下拉选择）"""
    warehouses = db.query(Warehouse).filter(Warehouse.status == WarehouseStatus.ACTIVE).all()
    
    data = [{
        "id": w.id,
        "name": w.name,
        "code": w.code
    } for w in warehouses]
    
    return success(data)


@router.get("/{warehouse_id}")
async def get_warehouse(
    warehouse_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取仓库详情"""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        return error("仓库不存在", 404)
    
    return success({
        "id": warehouse.id,
        "name": warehouse.name,
        "code": warehouse.code,
        "address": warehouse.address,
        "manager": warehouse.manager,
        "phone": warehouse.phone,
        "capacity": warehouse.capacity,
        "status": warehouse.status.value,
        "remark": warehouse.remark,
        "created_at": warehouse.created_at.isoformat() if warehouse.created_at else None,
        "updated_at": warehouse.updated_at.isoformat() if warehouse.updated_at else None
    })


@router.post("")
async def create_warehouse(
    request: WarehouseCreate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """创建仓库"""
    existing = db.query(Warehouse).filter(Warehouse.code == request.code).first()
    if existing:
        return error("仓库编码已存在")
    
    warehouse = Warehouse(
        name=request.name,
        code=request.code,
        address=request.address,
        manager=request.manager,
        phone=request.phone,
        capacity=request.capacity or 0,
        remark=request.remark,
        status=WarehouseStatus.ACTIVE
    )
    
    try:
        db.add(warehouse)
        db.commit()
        db.refresh(warehouse)
        
        logger.info(f"用户 {current_user.username} 创建仓库: {warehouse.name}")
        
        return success({
            "id": warehouse.id,
            "name": warehouse.name,
            "code": warehouse.code
        }, "创建成功")
    except Exception as e:
        db.rollback()
        logger.error(f"创建仓库失败: {e}")
        return error("创建仓库失败，请重试")


@router.put("/{warehouse_id}")
async def update_warehouse(
    warehouse_id: int,
    request: WarehouseUpdate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """更新仓库"""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        return error("仓库不存在", 404)
    
    if request.name is not None:
        warehouse.name = request.name
    if request.address is not None:
        warehouse.address = request.address
    if request.manager is not None:
        warehouse.manager = request.manager
    if request.phone is not None:
        warehouse.phone = request.phone
    if request.capacity is not None:
        warehouse.capacity = request.capacity
    if request.status is not None:
        warehouse.status = WarehouseStatus(request.status)
    if request.remark is not None:
        warehouse.remark = request.remark
    
    try:
        db.commit()
        
        logger.info(f"用户 {current_user.username} 更新仓库: {warehouse.name}")
        
        return success(None, "更新成功")
    except Exception as e:
        db.rollback()
        logger.error(f"更新仓库失败: {e}")
        return error("更新仓库失败，请重试")


@router.delete("/{warehouse_id}")
async def delete_warehouse(
    warehouse_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """删除仓库（仅管理员）"""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        return error("仓库不存在", 404)
    
    # 检查是否有关联数据
    from ..models.inventory import Inventory
    inventory_count = db.query(Inventory).filter(Inventory.warehouse_id == warehouse_id).count()
    if inventory_count > 0:
        return error(f"该仓库有 {inventory_count} 条库存记录，无法删除")
    
    try:
        db.delete(warehouse)
        db.commit()
        
        logger.info(f"用户 {current_user.username} 删除仓库: {warehouse.name}")
        
        return success(None, "删除成功")
    except Exception as e:
        db.rollback()
        logger.error(f"删除仓库失败: {e}")
        return error("删除仓库失败，请重试")

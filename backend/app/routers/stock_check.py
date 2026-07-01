from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import Optional
from datetime import datetime
from ..database import get_db
from ..models.stock_check import StockCheck, StockCheckItem, StockCheckStatus
from ..models.inventory import Inventory
from ..models.warehouse import Warehouse
from ..models.product import Product
from ..models.user import User
from ..schemas.stock_check import StockCheckCreate, StockCheckItemUpdate
from ..utils import get_current_user, require_roles, success, error, page_response, logger

router = APIRouter(prefix="/api/stock-checks", tags=["库存盘点"])


def generate_order_no() -> str:
    """生成盘点单号"""
    now = datetime.now()
    return f"PD{now.strftime('%Y%m%d%H%M%S')}{now.microsecond // 1000:03d}"


@router.get("")
async def get_stock_checks(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    warehouse_id: Optional[int] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取盘点单列表"""
    query = db.query(StockCheck).options(
        joinedload(StockCheck.warehouse),
        joinedload(StockCheck.operator)
    )
    
    if keyword:
        query = query.filter(StockCheck.order_no.like(f"%{keyword}%"))
    
    if warehouse_id:
        query = query.filter(StockCheck.warehouse_id == warehouse_id)
    
    if status:
        query = query.filter(StockCheck.status == status)
    
    total = query.count()
    checks = query.order_by(StockCheck.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    data = [{
        "id": c.id,
        "order_no": c.order_no,
        "warehouse_id": c.warehouse_id,
        "warehouse_name": c.warehouse.name if c.warehouse else None,
        "status": c.status.value,
        "remark": c.remark,
        "operator_id": c.operator_id,
        "operator_name": c.operator.nickname or c.operator.username if c.operator else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None
    } for c in checks]
    
    return page_response(data, total, page, page_size)


@router.get("/{check_id}")
async def get_stock_check(
    check_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取盘点单详情"""
    check = db.query(StockCheck).options(
        joinedload(StockCheck.warehouse),
        joinedload(StockCheck.operator),
        joinedload(StockCheck.items).joinedload(StockCheckItem.product)
    ).filter(StockCheck.id == check_id).first()
    
    if not check:
        return error("盘点单不存在", 404)
    
    items = [{
        "id": item.id,
        "product_id": item.product_id,
        "product_name": item.product.name if item.product else None,
        "product_code": item.product.code if item.product else None,
        "product_unit": item.product.unit if item.product else None,
        "system_qty": item.system_qty,
        "actual_qty": item.actual_qty,
        "diff_qty": item.diff_qty
    } for item in check.items]
    
    return success({
        "id": check.id,
        "order_no": check.order_no,
        "warehouse_id": check.warehouse_id,
        "warehouse_name": check.warehouse.name if check.warehouse else None,
        "status": check.status.value,
        "remark": check.remark,
        "operator_id": check.operator_id,
        "operator_name": check.operator.nickname or check.operator.username if check.operator else None,
        "items": items,
        "created_at": check.created_at.isoformat() if check.created_at else None,
        "updated_at": check.updated_at.isoformat() if check.updated_at else None
    })


@router.post("")
async def create_stock_check(
    request: StockCheckCreate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """创建盘点单"""
    # 验证仓库
    warehouse = db.query(Warehouse).filter(Warehouse.id == request.warehouse_id).first()
    if not warehouse:
        return error("仓库不存在")
    
    # 创建盘点单
    stock_check = StockCheck(
        order_no=generate_order_no(),
        warehouse_id=request.warehouse_id,
        remark=request.remark,
        operator_id=current_user.id,
        status=StockCheckStatus.PENDING
    )
    
    try:
        db.add(stock_check)
        db.flush()
        
        # 创建盘点明细
        for item in request.items:
            # 获取系统库存
            inventory = db.query(Inventory).filter(
                Inventory.warehouse_id == request.warehouse_id,
                Inventory.product_id == item.product_id
            ).first()
            
            system_qty = inventory.quantity if inventory else 0
            diff_qty = item.actual_qty - system_qty
            
            check_item = StockCheckItem(
                check_id=stock_check.id,
                product_id=item.product_id,
                system_qty=system_qty,
                actual_qty=item.actual_qty,
                diff_qty=diff_qty
            )
            db.add(check_item)
        
        db.commit()
        db.refresh(stock_check)
        
        logger.info(f"用户 {current_user.username} 创建盘点单: {stock_check.order_no}")
        
        return success({
            "id": stock_check.id,
            "order_no": stock_check.order_no
        }, "创建成功")
    except Exception as e:
        db.rollback()
        logger.error(f"创建盘点单失败: {e}")
        return error("创建盘点单失败，请重试")


@router.put("/{check_id}/complete")
async def complete_stock_check(
    check_id: int,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """完成盘点（更新库存）"""
    check = db.query(StockCheck).options(
        joinedload(StockCheck.items)
    ).filter(StockCheck.id == check_id).first()
    
    if not check:
        return error("盘点单不存在", 404)
    
    if check.status != StockCheckStatus.PENDING:
        return error("只能完成进行中的盘点单")
    
    try:
        # 更新库存
        for item in check.items:
            inventory = db.query(Inventory).filter(
                Inventory.warehouse_id == check.warehouse_id,
                Inventory.product_id == item.product_id
            ).first()
            
            if inventory:
                inventory.quantity = item.actual_qty
            else:
                # 如果没有库存记录但盘点有数，则创建
                if item.actual_qty > 0:
                    inventory = Inventory(
                        warehouse_id=check.warehouse_id,
                        product_id=item.product_id,
                        quantity=item.actual_qty
                    )
                    db.add(inventory)
        
        check.status = StockCheckStatus.COMPLETED
        db.commit()
        
        logger.info(f"用户 {current_user.username} 完成盘点单: {check.order_no}")
        
        return success(None, "盘点完成，库存已更新")
    except Exception as e:
        db.rollback()
        logger.error(f"完成盘点单失败: {e}")
        return error("盘点完成失败，请重试")


@router.put("/{check_id}/cancel")
async def cancel_stock_check(
    check_id: int,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """取消盘点单"""
    check = db.query(StockCheck).filter(StockCheck.id == check_id).first()
    
    if not check:
        return error("盘点单不存在", 404)
    
    if check.status != StockCheckStatus.PENDING:
        return error("只能取消进行中的盘点单")
    
    try:
        check.status = StockCheckStatus.CANCELLED
        db.commit()
        
        return success(None, "取消成功")
    except Exception as e:
        db.rollback()
        logger.error(f"取消盘点单失败: {e}")
        return error("取消盘点单失败，请重试")

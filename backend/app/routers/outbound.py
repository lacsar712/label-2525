from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import Optional
from datetime import datetime
from ..database import get_db
from ..models.outbound import Outbound, OutboundItem, OutboundType, OutboundStatus
from ..models.inventory import Inventory
from ..models.warehouse import Warehouse
from ..models.product import Product
from ..models.user import User
from ..schemas.outbound import OutboundCreate, OutboundUpdate
from ..utils import get_current_user, require_roles, success, error, page_response, logger

router = APIRouter(prefix="/api/outbounds", tags=["出库管理"])


def generate_order_no() -> str:
    """生成出库单号"""
    now = datetime.now()
    return f"CK{now.strftime('%Y%m%d%H%M%S')}{now.microsecond // 1000:03d}"


@router.get("")
async def get_outbounds(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    warehouse_id: Optional[int] = None,
    type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取出库单列表"""
    query = db.query(Outbound).options(
        joinedload(Outbound.warehouse),
        joinedload(Outbound.operator)
    )
    
    if keyword:
        query = query.filter(
            or_(
                Outbound.order_no.like(f"%{keyword}%"),
                Outbound.customer.like(f"%{keyword}%")
            )
        )
    
    if warehouse_id:
        query = query.filter(Outbound.warehouse_id == warehouse_id)
    
    if type:
        query = query.filter(Outbound.type == type)
    
    if status:
        query = query.filter(Outbound.status == status)
    
    total = query.count()
    outbounds = query.order_by(Outbound.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    data = [{
        "id": o.id,
        "order_no": o.order_no,
        "warehouse_id": o.warehouse_id,
        "warehouse_name": o.warehouse.name if o.warehouse else None,
        "type": o.type.value,
        "customer": o.customer,
        "status": o.status.value,
        "remark": o.remark,
        "operator_id": o.operator_id,
        "operator_name": o.operator.nickname or o.operator.username if o.operator else None,
        "created_at": o.created_at.isoformat() if o.created_at else None,
        "updated_at": o.updated_at.isoformat() if o.updated_at else None
    } for o in outbounds]
    
    return page_response(data, total, page, page_size)


@router.get("/{outbound_id}")
async def get_outbound(
    outbound_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取出库单详情"""
    outbound = db.query(Outbound).options(
        joinedload(Outbound.warehouse),
        joinedload(Outbound.operator),
        joinedload(Outbound.items).joinedload(OutboundItem.product)
    ).filter(Outbound.id == outbound_id).first()
    
    if not outbound:
        return error("出库单不存在", 404)
    
    items = [{
        "id": item.id,
        "product_id": item.product_id,
        "product_name": item.product.name if item.product else None,
        "product_code": item.product.code if item.product else None,
        "product_unit": item.product.unit if item.product else None,
        "quantity": item.quantity,
        "price": float(item.price) if item.price else 0
    } for item in outbound.items]
    
    return success({
        "id": outbound.id,
        "order_no": outbound.order_no,
        "warehouse_id": outbound.warehouse_id,
        "warehouse_name": outbound.warehouse.name if outbound.warehouse else None,
        "type": outbound.type.value,
        "customer": outbound.customer,
        "status": outbound.status.value,
        "remark": outbound.remark,
        "operator_id": outbound.operator_id,
        "operator_name": outbound.operator.nickname or outbound.operator.username if outbound.operator else None,
        "items": items,
        "created_at": outbound.created_at.isoformat() if outbound.created_at else None,
        "updated_at": outbound.updated_at.isoformat() if outbound.updated_at else None
    })


@router.post("")
async def create_outbound(
    request: OutboundCreate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """创建出库单"""
    # 验证仓库
    warehouse = db.query(Warehouse).filter(Warehouse.id == request.warehouse_id).first()
    if not warehouse:
        return error("仓库不存在")
    
    # 验证商品和库存
    for item in request.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            return error(f"商品ID {item.product_id} 不存在")
        
        # 检查库存是否充足
        inventory = db.query(Inventory).filter(
            Inventory.warehouse_id == request.warehouse_id,
            Inventory.product_id == item.product_id
        ).first()
        
        if not inventory or inventory.quantity < item.quantity:
            return error(f"商品 {product.name} 库存不足，当前库存: {inventory.quantity if inventory else 0}")
    
    # 创建出库单
    outbound = Outbound(
        order_no=generate_order_no(),
        warehouse_id=request.warehouse_id,
        type=OutboundType(request.type) if request.type else OutboundType.SALE,
        customer=request.customer,
        remark=request.remark,
        operator_id=current_user.id,
        status=OutboundStatus.PENDING
    )
    
    try:
        db.add(outbound)
        db.flush()
        
        # 创建出库明细
        for item in request.items:
            outbound_item = OutboundItem(
                outbound_id=outbound.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price=item.price or 0
            )
            db.add(outbound_item)
        
        db.commit()
        db.refresh(outbound)
        
        logger.info(f"用户 {current_user.username} 创建出库单: {outbound.order_no}")
        
        return success({
            "id": outbound.id,
            "order_no": outbound.order_no
        }, "创建成功")
    except Exception as e:
        db.rollback()
        logger.error(f"创建出库单失败: {e}")
        return error("创建出库单失败，请重试")


@router.put("/{outbound_id}/approve")
async def approve_outbound(
    outbound_id: int,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """审核出库单"""
    outbound = db.query(Outbound).options(
        joinedload(Outbound.items).joinedload(OutboundItem.product)
    ).filter(Outbound.id == outbound_id).first()
    
    if not outbound:
        return error("出库单不存在", 404)
    
    if outbound.status != OutboundStatus.PENDING:
        return error("只能审核待审核状态的出库单")
    
    try:
        # 再次检查并扣减库存
        for item in outbound.items:
            inventory = db.query(Inventory).filter(
                Inventory.warehouse_id == outbound.warehouse_id,
                Inventory.product_id == item.product_id
            ).first()
            
            if not inventory or inventory.quantity < item.quantity:
                db.rollback()
                return error(f"商品 {item.product.name} 库存不足，无法审核出库")
            
            inventory.quantity -= item.quantity
        
        outbound.status = OutboundStatus.APPROVED
        db.commit()
        
        logger.info(f"用户 {current_user.username} 审核出库单: {outbound.order_no}")
        
        return success(None, "审核成功")
    except Exception as e:
        db.rollback()
        logger.error(f"审核出库单失败: {e}")
        return error("审核出库单失败，请重试")


@router.put("/{outbound_id}/reject")
async def reject_outbound(
    outbound_id: int,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """驳回出库单"""
    outbound = db.query(Outbound).filter(Outbound.id == outbound_id).first()
    
    if not outbound:
        return error("出库单不存在", 404)
    
    if outbound.status != OutboundStatus.PENDING:
        return error("只能驳回待审核状态的出库单")
    
    try:
        outbound.status = OutboundStatus.REJECTED
        db.commit()
        
        return success(None, "驳回成功")
    except Exception as e:
        db.rollback()
        logger.error(f"驳回出库单失败: {e}")
        return error("驳回出库单失败，请重试")


@router.delete("/{outbound_id}")
async def delete_outbound(
    outbound_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """删除出库单"""
    outbound = db.query(Outbound).filter(Outbound.id == outbound_id).first()
    
    if not outbound:
        return error("出库单不存在", 404)
    
    if outbound.status == OutboundStatus.APPROVED:
        return error("已审核的出库单不能删除")
    
    try:
        db.delete(outbound)
        db.commit()
        
        logger.info(f"用户 {current_user.username} 删除出库单: {outbound.order_no}")
        
        return success(None, "删除成功")
    except Exception as e:
        db.rollback()
        logger.error(f"删除出库单失败: {e}")
        return error("删除出库单失败，请重试")

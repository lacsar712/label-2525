from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import Optional
from datetime import datetime
from ..database import get_db
from ..models.inbound import Inbound, InboundItem, InboundType, InboundStatus
from ..models.inventory import Inventory
from ..models.warehouse import Warehouse
from ..models.product import Product
from ..models.user import User
from ..schemas.inbound import InboundCreate
from ..utils import get_current_user, require_roles, success, error, page_response, logger

router = APIRouter(prefix="/api/inbounds", tags=["入库管理"])


def generate_order_no() -> str:
    now = datetime.now()
    return f"RK{now.strftime('%Y%m%d%H%M%S')}{now.microsecond // 1000:03d}"


@router.get("")
async def get_inbounds(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    warehouse_id: Optional[int] = None,
    type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Inbound).options(joinedload(Inbound.warehouse), joinedload(Inbound.operator))
    if keyword:
        query = query.filter(or_(Inbound.order_no.like(f"%{keyword}%"), Inbound.supplier.like(f"%{keyword}%")))
    if warehouse_id:
        query = query.filter(Inbound.warehouse_id == warehouse_id)
    if type:
        query = query.filter(Inbound.type == type)
    if status:
        query = query.filter(Inbound.status == status)
    total = query.count()
    inbounds = query.order_by(Inbound.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    data = [{
        "id": i.id, "order_no": i.order_no, "warehouse_id": i.warehouse_id,
        "warehouse_name": i.warehouse.name if i.warehouse else None,
        "type": i.type.value, "supplier": i.supplier, "status": i.status.value,
        "operator_name": i.operator.nickname or i.operator.username if i.operator else None,
        "created_at": i.created_at.isoformat() if i.created_at else None
    } for i in inbounds]
    return page_response(data, total, page, page_size)


@router.get("/{inbound_id}")
async def get_inbound(inbound_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inbound = db.query(Inbound).options(
        joinedload(Inbound.warehouse), joinedload(Inbound.operator),
        joinedload(Inbound.items).joinedload(InboundItem.product)
    ).filter(Inbound.id == inbound_id).first()
    if not inbound:
        return error("入库单不存在", 404)
    items = [{"id": item.id, "product_id": item.product_id, "product_name": item.product.name if item.product else None,
              "product_code": item.product.code if item.product else None, "product_unit": item.product.unit if item.product else None,
              "quantity": item.quantity, "price": float(item.price) if item.price else 0} for item in inbound.items]
    return success({
        "id": inbound.id, "order_no": inbound.order_no, "warehouse_id": inbound.warehouse_id,
        "warehouse_name": inbound.warehouse.name if inbound.warehouse else None, "type": inbound.type.value,
        "supplier": inbound.supplier, "status": inbound.status.value, "remark": inbound.remark, "items": items,
        "created_at": inbound.created_at.isoformat() if inbound.created_at else None
    })


@router.post("")
async def create_inbound(request: InboundCreate, current_user: User = Depends(require_roles("admin", "warehouse")), db: Session = Depends(get_db)):
    warehouse = db.query(Warehouse).filter(Warehouse.id == request.warehouse_id).first()
    if not warehouse:
        return error("仓库不存在")
    for item in request.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            return error(f"商品ID {item.product_id} 不存在")
    try:
        inbound = Inbound(order_no=generate_order_no(), warehouse_id=request.warehouse_id,
                          type=InboundType(request.type) if request.type else InboundType.PURCHASE,
                          supplier=request.supplier, remark=request.remark, operator_id=current_user.id, status=InboundStatus.PENDING)
        db.add(inbound)
        db.flush()
        for item in request.items:
            db.add(InboundItem(inbound_id=inbound.id, product_id=item.product_id, quantity=item.quantity, price=item.price or 0))
        db.commit()
        logger.info(f"用户 {current_user.username} 创建入库单: {inbound.order_no}")
        return success({"id": inbound.id, "order_no": inbound.order_no}, "创建成功")
    except Exception as e:
        db.rollback()
        logger.error(f"创建入库单失败: {e}")
        return error("创建入库单失败，请重试")


@router.put("/{inbound_id}/approve")
async def approve_inbound(inbound_id: int, current_user: User = Depends(require_roles("admin", "warehouse")), db: Session = Depends(get_db)):
    inbound = db.query(Inbound).options(joinedload(Inbound.items)).filter(Inbound.id == inbound_id).first()
    if not inbound:
        return error("入库单不存在", 404)
    if inbound.status != InboundStatus.PENDING:
        return error("只能审核待审核状态的入库单")
    try:
        for item in inbound.items:
            inventory = db.query(Inventory).filter(Inventory.warehouse_id == inbound.warehouse_id, Inventory.product_id == item.product_id).first()
            if inventory:
                inventory.quantity += item.quantity
            else:
                db.add(Inventory(warehouse_id=inbound.warehouse_id, product_id=item.product_id, quantity=item.quantity))
        inbound.status = InboundStatus.APPROVED
        db.commit()
        logger.info(f"用户 {current_user.username} 审核入库单: {inbound.order_no}")
        return success(None, "审核成功")
    except Exception as e:
        db.rollback()
        logger.error(f"审核入库单失败: {e}")
        return error("审核入库单失败，请重试")


@router.put("/{inbound_id}/reject")
async def reject_inbound(inbound_id: int, current_user: User = Depends(require_roles("admin", "warehouse")), db: Session = Depends(get_db)):
    inbound = db.query(Inbound).filter(Inbound.id == inbound_id).first()
    if not inbound:
        return error("入库单不存在", 404)
    if inbound.status != InboundStatus.PENDING:
        return error("只能驳回待审核状态的入库单")
    try:
        inbound.status = InboundStatus.REJECTED
        db.commit()
        return success(None, "驳回成功")
    except Exception as e:
        db.rollback()
        logger.error(f"驳回入库单失败: {e}")
        return error("驳回入库单失败，请重试")


@router.delete("/{inbound_id}")
async def delete_inbound(inbound_id: int, current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    inbound = db.query(Inbound).filter(Inbound.id == inbound_id).first()
    if not inbound:
        return error("入库单不存在", 404)
    if inbound.status == InboundStatus.APPROVED:
        return error("已审核的入库单不能删除")
    try:
        db.delete(inbound)
        db.commit()
        return success(None, "删除成功")
    except Exception as e:
        db.rollback()
        logger.error(f"删除入库单失败: {e}")
        return error("删除入库单失败，请重试")

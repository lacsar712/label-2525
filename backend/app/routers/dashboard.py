from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from ..database import get_db
from ..models.product import Product
from ..models.inventory import Inventory
from ..models.inbound import Inbound, InboundStatus
from ..models.outbound import Outbound, OutboundStatus
from ..models.user import User
from ..utils import get_current_user, success

router = APIRouter(prefix="/api/dashboard", tags=["仪表盘"])


@router.get("/stats")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取仪表盘统计数据"""
    
    # 1. 基础统计
    product_count = db.query(Product).count()
    
    # 计算总库存数量
    total_inventory = db.query(func.sum(Inventory.quantity)).scalar() or 0
    
    # 今日入库单
    today = datetime.now().date()
    today_inbound = db.query(Inbound).filter(
        func.date(Inbound.created_at) == today,
        Inbound.status == InboundStatus.APPROVED
    ).count()
    
    # 今日出库单
    today_outbound = db.query(Outbound).filter(
        func.date(Outbound.created_at) == today,
        Outbound.status == OutboundStatus.APPROVED
    ).count()
    
    # 2. 库存预警
    # 低库存
    low_stock_count = 0
    # 高库存
    high_stock_count = 0
    
    inventories = db.query(Inventory).join(Product).all()
    for inv in inventories:
        if inv.quantity < inv.product.min_stock:
            low_stock_count += 1
        elif inv.quantity > inv.product.max_stock:
            high_stock_count += 1
            
    # 3. 近7天入库/出库趋势
    dates = []
    inbound_data = []
    outbound_data = []
    
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        date_str = d.strftime("%Y-%m-%d")
        dates.append(date_str)
        
        # 入库数量
        in_qty = db.query(func.count(Inbound.id)).filter(
            func.date(Inbound.created_at) == d,
            Inbound.status == InboundStatus.APPROVED
        ).scalar()
        inbound_data.append(in_qty)
        
        # 出库数量
        out_qty = db.query(func.count(Outbound.id)).filter(
            func.date(Outbound.created_at) == d,
            Outbound.status == OutboundStatus.APPROVED
        ).scalar()
        outbound_data.append(out_qty)
    
    return success({
        "overview": {
            "product_count": product_count,
            "total_inventory": int(total_inventory),
            "today_inbound": today_inbound,
            "today_outbound": today_outbound
        },
        "warnings": {
            "low_stock": low_stock_count,
            "high_stock": high_stock_count
        },
        "trend": {
            "dates": dates,
            "inbound": inbound_data,
            "outbound": outbound_data
        }
    })

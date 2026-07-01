from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class OutboundItemCreate(BaseModel):
    """出库明细创建"""
    product_id: int = Field(..., description="商品ID")
    quantity: int = Field(..., gt=0, description="数量")
    price: Optional[Decimal] = Field(Decimal("0"), ge=0, description="单价")


class OutboundCreate(BaseModel):
    """创建出库单"""
    warehouse_id: int = Field(..., description="仓库ID")
    type: str = Field("sale", description="出库类型")
    customer: Optional[str] = Field(None, max_length=100, description="客户")
    remark: Optional[str] = Field(None, description="备注")
    items: List[OutboundItemCreate] = Field(..., min_length=1, description="出库明细")


class OutboundUpdate(BaseModel):
    """更新出库单"""
    customer: Optional[str] = Field(None, max_length=100, description="客户")
    remark: Optional[str] = Field(None, description="备注")


class OutboundItemResponse(BaseModel):
    """出库明细响应"""
    id: int
    product_id: int
    product_name: Optional[str] = None
    product_code: Optional[str] = None
    product_unit: Optional[str] = None
    quantity: int
    price: Decimal
    
    class Config:
        from_attributes = True


class OutboundResponse(BaseModel):
    """出库单响应"""
    id: int
    order_no: str
    warehouse_id: int
    warehouse_name: Optional[str] = None
    type: str
    customer: Optional[str] = None
    status: str
    remark: Optional[str] = None
    operator_id: int
    operator_name: Optional[str] = None
    items: Optional[List[OutboundItemResponse]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

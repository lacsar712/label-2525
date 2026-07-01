from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class InboundItemCreate(BaseModel):
    """入库明细创建"""
    product_id: int = Field(..., description="商品ID")
    quantity: int = Field(..., gt=0, description="数量")
    price: Optional[Decimal] = Field(Decimal("0"), ge=0, description="单价")


class InboundCreate(BaseModel):
    """创建入库单"""
    warehouse_id: int = Field(..., description="仓库ID")
    type: str = Field("purchase", description="入库类型")
    supplier: Optional[str] = Field(None, max_length=100, description="供应商")
    remark: Optional[str] = Field(None, description="备注")
    items: List[InboundItemCreate] = Field(..., min_length=1, description="入库明细")


class InboundUpdate(BaseModel):
    """更新入库单"""
    supplier: Optional[str] = Field(None, max_length=100, description="供应商")
    remark: Optional[str] = Field(None, description="备注")


class InboundItemResponse(BaseModel):
    """入库明细响应"""
    id: int
    product_id: int
    product_name: Optional[str] = None
    product_code: Optional[str] = None
    product_unit: Optional[str] = None
    quantity: int
    price: Decimal
    
    class Config:
        from_attributes = True


class InboundResponse(BaseModel):
    """入库单响应"""
    id: int
    order_no: str
    warehouse_id: int
    warehouse_name: Optional[str] = None
    type: str
    supplier: Optional[str] = None
    status: str
    remark: Optional[str] = None
    operator_id: int
    operator_name: Optional[str] = None
    items: Optional[List[InboundItemResponse]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

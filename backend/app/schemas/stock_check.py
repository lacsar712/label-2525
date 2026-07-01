from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class StockCheckItemCreate(BaseModel):
    """盘点明细创建"""
    product_id: int = Field(..., description="商品ID")
    actual_qty: int = Field(..., ge=0, description="实际数量")


class StockCheckCreate(BaseModel):
    """创建盘点单"""
    warehouse_id: int = Field(..., description="仓库ID")
    remark: Optional[str] = Field(None, description="备注")
    items: List[StockCheckItemCreate] = Field(..., min_length=1, description="盘点明细")


class StockCheckItemUpdate(BaseModel):
    """更新盘点明细"""
    actual_qty: int = Field(..., ge=0, description="实际数量")


class StockCheckItemResponse(BaseModel):
    """盘点明细响应"""
    id: int
    product_id: int
    product_name: Optional[str] = None
    product_code: Optional[str] = None
    product_unit: Optional[str] = None
    system_qty: int
    actual_qty: int
    diff_qty: int
    
    class Config:
        from_attributes = True


class StockCheckResponse(BaseModel):
    """盘点单响应"""
    id: int
    order_no: str
    warehouse_id: int
    warehouse_name: Optional[str] = None
    status: str
    remark: Optional[str] = None
    operator_id: int
    operator_name: Optional[str] = None
    items: Optional[List[StockCheckItemResponse]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

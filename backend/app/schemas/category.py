from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CategoryBase(BaseModel):
    """分类基础模型"""
    name: str = Field(..., min_length=1, max_length=100, description="分类名称")
    parent_id: Optional[int] = Field(None, description="父分类ID")
    sort: Optional[int] = Field(0, ge=0, description="排序")


class CategoryCreate(CategoryBase):
    """创建分类"""
    pass


class CategoryUpdate(BaseModel):
    """更新分类"""
    name: Optional[str] = Field(None, max_length=100, description="分类名称")
    parent_id: Optional[int] = Field(None, description="父分类ID")
    sort: Optional[int] = Field(None, ge=0, description="排序")
    status: Optional[str] = Field(None, description="状态")


class CategoryResponse(BaseModel):
    """分类响应"""
    id: int
    name: str
    parent_id: Optional[int] = None
    sort: int
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    children: Optional[List['CategoryResponse']] = None
    
    class Config:
        from_attributes = True


CategoryResponse.model_rebuild()

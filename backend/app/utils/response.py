from typing import Any, Optional, TypeVar, Generic
from pydantic import BaseModel

T = TypeVar('T')


class ResponseModel(BaseModel, Generic[T]):
    """统一响应模型"""
    code: int = 200
    message: str = "success"
    data: Optional[T] = None


class PageResponse(BaseModel, Generic[T]):
    """分页响应模型"""
    code: int = 200
    message: str = "success"
    data: Optional[T] = None
    total: int = 0
    page: int = 1
    page_size: int = 10


def success(data: Any = None, message: str = "success") -> dict:
    """成功响应"""
    return {
        "code": 200,
        "message": message,
        "data": data
    }


def error(message: str = "error", code: int = 400) -> dict:
    """错误响应"""
    return {
        "code": code,
        "message": message,
        "data": None
    }


def page_response(data: Any, total: int, page: int = 1, page_size: int = 10) -> dict:
    """分页响应"""
    return {
        "code": 200,
        "message": "success",
        "data": data,
        "total": total,
        "page": page,
        "page_size": page_size
    }

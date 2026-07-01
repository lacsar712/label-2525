from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from ..database import get_db
from ..models.category import Category, CategoryStatus
from ..models.user import User
from ..schemas.category import CategoryCreate, CategoryUpdate
from ..utils import get_current_user, require_roles, success, error, page_response, logger

router = APIRouter(prefix="/api/categories", tags=["分类管理"])


def build_category_tree(categories: List[Category], parent_id: Optional[int] = None) -> List[dict]:
    """构建分类树"""
    tree = []
    for cat in categories:
        if cat.parent_id == parent_id:
            node = {
                "id": cat.id,
                "name": cat.name,
                "parent_id": cat.parent_id,
                "sort": cat.sort,
                "status": cat.status.value,
                "children": build_category_tree(categories, cat.id)
            }
            tree.append(node)
    return sorted(tree, key=lambda x: x["sort"])


@router.get("")
async def get_categories(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取分类列表（分页）"""
    query = db.query(Category)
    
    if keyword:
        query = query.filter(Category.name.like(f"%{keyword}%"))
    
    total = query.count()
    categories = query.order_by(Category.sort, Category.id).offset((page - 1) * page_size).limit(page_size).all()
    
    data = [{
        "id": c.id,
        "name": c.name,
        "parent_id": c.parent_id,
        "sort": c.sort,
        "status": c.status.value,
        "created_at": c.created_at.isoformat() if c.created_at else None
    } for c in categories]
    
    return page_response(data, total, page, page_size)


@router.get("/tree")
async def get_category_tree(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取分类树"""
    categories = db.query(Category).filter(Category.status == CategoryStatus.ACTIVE).all()
    tree = build_category_tree(categories)
    return success(tree)


@router.get("/all")
async def get_all_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取所有分类（平铺）"""
    categories = db.query(Category).filter(Category.status == CategoryStatus.ACTIVE).order_by(Category.sort).all()
    
    data = [{
        "id": c.id,
        "name": c.name,
        "parent_id": c.parent_id
    } for c in categories]
    
    return success(data)


@router.get("/{category_id}")
async def get_category(
    category_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取分类详情"""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        return error("分类不存在", 404)
    
    return success({
        "id": category.id,
        "name": category.name,
        "parent_id": category.parent_id,
        "sort": category.sort,
        "status": category.status.value,
        "created_at": category.created_at.isoformat() if category.created_at else None
    })


@router.post("")
async def create_category(
    request: CategoryCreate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """创建分类"""
    if request.parent_id:
        parent = db.query(Category).filter(Category.id == request.parent_id).first()
        if not parent:
            return error("父分类不存在")
    
    category = Category(
        name=request.name,
        parent_id=request.parent_id,
        sort=request.sort or 0,
        status=CategoryStatus.ACTIVE
    )
    
    try:
        db.add(category)
        db.commit()
        db.refresh(category)
        
        logger.info(f"用户 {current_user.username} 创建分类: {category.name}")
        
        return success({
            "id": category.id,
            "name": category.name
        }, "创建成功")
    except Exception as e:
        db.rollback()
        logger.error(f"创建分类失败: {e}")
        return error("创建分类失败，请重试")


@router.put("/{category_id}")
async def update_category(
    category_id: int,
    request: CategoryUpdate,
    current_user: User = Depends(require_roles("admin", "warehouse")),
    db: Session = Depends(get_db)
):
    """更新分类"""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        return error("分类不存在", 404)
    
    if request.parent_id is not None:
        if request.parent_id == category_id:
            return error("不能将自己设为父分类")
        if request.parent_id:
            parent = db.query(Category).filter(Category.id == request.parent_id).first()
            if not parent:
                return error("父分类不存在")
        category.parent_id = request.parent_id
    
    if request.name is not None:
        category.name = request.name
    if request.sort is not None:
        category.sort = request.sort
    if request.status is not None:
        category.status = CategoryStatus(request.status)
    
    try:
        db.commit()
        
        logger.info(f"用户 {current_user.username} 更新分类: {category.name}")
        
        return success(None, "更新成功")
    except Exception as e:
        db.rollback()
        logger.error(f"更新分类失败: {e}")
        return error("更新分类失败，请重试")


@router.delete("/{category_id}")
async def delete_category(
    category_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """删除分类"""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        return error("分类不存在", 404)
    
    # 检查是否有子分类
    children_count = db.query(Category).filter(Category.parent_id == category_id).count()
    if children_count > 0:
        return error(f"该分类有 {children_count} 个子分类，无法删除")
    
    # 检查是否有关联商品
    from ..models.product import Product
    product_count = db.query(Product).filter(Product.category_id == category_id).count()
    if product_count > 0:
        return error(f"该分类有 {product_count} 个商品，无法删除")
    
    try:
        db.delete(category)
        db.commit()
        
        logger.info(f"用户 {current_user.username} 删除分类: {category.name}")
        
        return success(None, "删除成功")
    except Exception as e:
        db.rollback()
        logger.error(f"删除分类失败: {e}")
        return error("删除分类失败，请重试")

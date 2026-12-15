"""
分类关联辅助函数

软件/申请优先通过 category_id 关联分类表，category 字段仅保留为兼容冗余名称。
"""
from typing import Optional, Tuple

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from ..models.category import SoftwareCategory
from ..models.software import Software


def get_category_name(obj) -> Optional[str]:
    """返回对象当前有效的分类名称（优先取关联分类表中的最新名称）"""
    category_info = getattr(obj, "category_info", None)
    if category_info is not None:
        return category_info.name
    return getattr(obj, "category", None)


def resolve_category_for_write(
    db: Session,
    category_id: Optional[int] = None,
    category_name: Optional[str] = None,
) -> Tuple[Optional[int], Optional[str]]:
    """解析写入时传入的分类，返回 (category_id, category_name)

    - 优先使用 category_id，不存在时抛出 ValueError
    - 未传 id 时按名称匹配分类表；匹配成功则记录 id，未匹配则保留名称且 id 为空
    - 两者都未传（或名称为空字符串）时返回 (None, None)
    """
    if category_id is not None:
        category = db.query(SoftwareCategory).filter(SoftwareCategory.id == category_id).first()
        if not category:
            raise ValueError("软件分类不存在")
        return category.id, category.name

    if category_name is not None:
        name = category_name.strip() if isinstance(category_name, str) else category_name
        if not name:
            return None, None
        category = db.query(SoftwareCategory).filter(SoftwareCategory.name == name).first()
        if category:
            return category.id, category.name
        return None, name

    return None, None


def software_in_category_filter(category: SoftwareCategory):
    """构造“属于某分类的软件”过滤条件（兼容尚未回填 category_id 的历史数据）"""
    return or_(
        Software.category_id == category.id,
        and_(Software.category_id.is_(None), Software.category == category.name),
    )

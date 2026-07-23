from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional


class ChargeOffCategory(str, Enum):
    OTA = "OTA"
    ENTERPRISE = "企业协议"
    TRAVEL_AGENT = "旅行社"
    LONG_STAY = "长住客"


@dataclass
class ChargeOffClassification:
    """挂账分类结果实体"""
    transaction_no: str            # PMS 交易流水号，关联原始交易
    hotel_code: str                # 酒店编码
    amount: Decimal                # 挂账金额
    guest_name: Optional[str]      # 客人名称，对账用
    category: ChargeOffCategory    # 自动分类结果
    subject_code: str              # 会计科目编码
    agreement_no: Optional[str]    # 协议编号（企业/旅行社必填）
    classification_date: datetime  # 分类归属日期
    auto_classified: bool = True   # 是否系统自动分类
    create_at: Optional[datetime] = None  # 记录创建时间
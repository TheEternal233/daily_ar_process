from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

# 交易类型枚举
class PMSTransactionType(str, Enum):
    ROOM_FEE = "房费"
    OTHER_CONSUME = "杂费"
    DEPOSIT = "押金"
    CHARGE_OFF = "挂账"
    SETTLE = "结算"
    REFUND = "退款"
# 客源类型枚举
class PMSCustomerSourceType(str, Enum):
    OTA = "OTA"
    ENTERPRISE = "企业协议"
    TRAVEL_AGENT = "旅行社"
    LONG_STAY = "长住客"
    WALK_IN = "散客"
@dataclass
class PmsTransaction:
    """PMS交易记录实体，支撑【挂账自动分类】功能"""
    hotel_code: str                # 酒店编码，集团多门店
    room_no: Optional[str]          # 房号
    reservation_no: Optional[str]   # 预订单号，关联客源
    transaction_no: str            # PMS唯一交易流水号
    transaction_time: datetime     # 交易发生时间，筛选当日新增挂账
    amount: Decimal                # 交易金额

    # 核心字段1：区分交易类型，筛选挂账
    # 可选值：ROOM_FEE房费, OTHER_CONSUME杂费, DEPOSIT押金, CHARGE_OFF挂账, SETTLE结算, REFUND退款
    transaction_type: PMSTransactionType

    # 核心字段2：客源类型（自动分类结果/原始标识）
    # OTA / ENTERPRISE(企业协议) / TRAVEL_AGENT(旅行社) / LONG_STAY(长住客) / WALK_IN散客
    customer_source_type: PMSCustomerSourceType

    agreement_no: Optional[str]     # 协议编号（企业/旅行社协议）
    guest_name: Optional[str]       # 客人名称
    bill_no: Optional[str]          # 账单号
    remark: Optional[str]           # 备注信息
    create_at: datetime             # 记录入库时间
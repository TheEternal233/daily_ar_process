from datetime import datetime
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field


# --- PMS 押金状态枚举 ---
class PMSDepositStatus(str, Enum):
    UN_RECONCILED = "未核销"
    RECONCILED = "已核销"
    ABNORMAL = "异常"


class PMSDepositTransaction(BaseModel):
    """PMS 押金交易记录实体（精简核心字段）"""
    deposit_id: str = Field(..., title="押金记录 ID", description="主键")
    store_code: str = Field(..., title="门店编码")
    room_order_no: str = Field(..., title="房号/入住单号")

    pms_internal_preauth_no: str = Field(..., title="PMS 内部预授权单号")

    # 关联匹配核心键
    related_bank_preauth_no: str = Field(..., title="关联银行预授权单号", description="匹配核心键")

    total_deposit_amount: Decimal = Field(..., title="押金总额")
    current_write_off_refund_amount: Decimal = Field(Decimal(0), title="本次冲销/退款金额")
    remaining_deposit: Decimal = Field(..., title="剩余押金")

    deposit_status: PMSDepositStatus = Field(..., title="押金状态", description="未核销 / 已核销 / 异常")
    operation_time: datetime = Field(..., title="操作时间")
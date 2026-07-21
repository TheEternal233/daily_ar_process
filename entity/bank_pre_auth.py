from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# --- 银行流水状态枚举 ---
class BankTransStatus(str, Enum):
    WAITING_MATCH = "待匹配"
    MATCHED = "已匹配"
    ABNORMAL = "异常"


# --- 银行操作类型枚举 ---
class BankTransType(str, Enum):
    PRE_AUTHORIZATION = "预授权"
    COMPLETE = "完成"
    REVOKE = "撤销"
    REFUND = "退款"


class BankPreAuthFlow(BaseModel):
    """银行预授权流水实体（精简核心字段）"""
    flow_id: str = Field(..., title="流水 ID", description="主键")
    store_code: str = Field(..., title="门店编码")

    # 匹配核心键
    bank_preauth_no: str = Field(..., title="银行预授权单号", description="匹配核心键")

    transaction_time: datetime = Field(..., title="交易时间")
    frozen_amount: Decimal = Field(..., title="冻结/完成金额", description="预授权时存入/完成的金额")

    operation_type: BankTransType = Field(..., title="操作类型", description="预授权 / 完成 / 撤销 / 退款")

    actual_settlement_amount: Decimal = Field(Decimal(0), title="实际结算金额")
    handling_fee: Decimal = Field(Decimal(0), title="手续费")

    transaction_status: BankTransStatus = Field(..., title="交易状态", description="待匹配 / 已匹配 / 异常")

    # 匹配回填字段
    matched_pms_deposit_id: Optional[str] = Field(None, title="对应 PMS 押金 ID", description="匹配回填")
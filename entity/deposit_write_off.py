from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field

class WriteOffBizType(str, Enum):
    TRAN_TO_ROOM_FEE="押金转房费"
    DEPOSIT_REFUND="押金退款"
class DepositWriteOffRecord(BaseModel):
    """押金冲销入账记录实体"""
    store_code: str = Field(title="门店编码")
    bank_preauth_no: str = Field(title="银行预授权单号")
    deposit_id: str = Field(title="PMS押金ID")
    biz_type: WriteOffBizType = Field(title="业务类型")
    write_off_amount: Decimal = Field(title="冲销金额")
    handling_fee: Decimal = Field(title="手续费")
    bank_trans_time: datetime = Field(title="银行交易时间")
    remark: str = Field(default="", title="备注")

class WriteOffResult(BaseModel):
    """冲销单条处理返回载体"""
    can_generate: bool
    write_off_record: Optional[DepositWriteOffRecord] =None
    err_msg: str=""

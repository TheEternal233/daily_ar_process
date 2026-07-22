from decimal import Decimal

import pandas as pd

from entity.pms_deposit import PMSDepositStatus
from mapping.base import _to_decimal, _convert_datetime

SIMPLE_MAP={
        "押金记录ID":"deposit_id",
        "门店编码":"store_code",
        "房号/入住单号":"room_order_no",
        "PMS内部预授权单号":"pms_internal_preauth_no",
        "关联银行预授权单号":"related_bank_preauth_no",

    }

CONVERT_MAP={
        "押金总额":("total_deposit_amount",lambda v:_to_decimal(v) ),
        "本次冲销/退款金额":("current_write_off_refund_amount",lambda v:_to_decimal(v) ),
        "剩余押金":("remaining_deposit",lambda v:_to_decimal(v) ),
        "押金状态":("deposit_status",lambda v:PMSDepositStatus(v.strip())),
        "操作时间":("operation_time",_convert_datetime),
    }
def build_mapping():
    res = {}
    for h,f in SIMPLE_MAP.items():
        res[h] = (f, lambda v:v)
    for h,(f,func) in CONVERT_MAP.items():
        res[h] = (f, func)
    return res
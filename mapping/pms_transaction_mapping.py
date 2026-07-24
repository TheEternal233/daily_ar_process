from decimal import Decimal

import pandas as pd

from entity.pms_deposit import PMSDepositStatus
from mapping.base import _to_decimal, _convert_datetime
from entity.PmsTransaction import PMSTransactionType, PMSCustomerSourceType

SIMPLE_MAP={
        "酒店编码":"hotel_code",
        "房号":"room_no",
        "预订单号":"reservation_no",
        "PMS唯一交易流水号":"transaction_no",
        "协议编号":"agreement_no",
        "客人名称":"guest_name",
        "账单号":"bill_no",
        "备注信息":"remark"



    }

CONVERT_MAP={
        "交易时间":("transaction_time",_convert_datetime),
        "交易金额":("amount",lambda v:_to_decimal(v) ),
        "交易类型":("transaction_type",lambda v:PMSTransactionType(v.strip())),
        "客源类型":("customer_source_type",lambda v:PMSCustomerSourceType(v.strip())),
        "记录入库时间":("create_at",_convert_datetime),

    }
def build_mapping():
    res = {}
    for h,f in SIMPLE_MAP.items():
        res[h] = (f, lambda v:v)
    for h,(f,func) in CONVERT_MAP.items():
        res[h] = (f, func)
    return res
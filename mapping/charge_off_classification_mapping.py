from decimal import Decimal

import pandas as pd

from entity.ChargeOffClassification import ChargeOffCategory
from entity.pms_deposit import PMSDepositStatus
from mapping.base import _to_decimal, _convert_datetime
from entity.PmsTransaction import PMSTransactionType, PMSCustomerSourceType

SIMPLE_MAP={
        "酒店编码":"hotel_code",
        "PMS唯一交易流水号":"transaction_no",
        "协议编号":"agreement_no",
        "客人名称":"guest_name",
        "会计科目编码":"subject_code",
        "是否系统自动分类":"auto_classified"



    }

CONVERT_MAP={
        "交易金额":("amount",lambda v:_to_decimal(v) ),
        "记录入库时间":("create_at",_convert_datetime),
        "分类结果":("category",lambda v:ChargeOffCategory(v.strip())),
        "分类归属日期":("classification_date",_convert_datetime),

    }
def build_mapping():
    res = {}
    for h,f in SIMPLE_MAP.items():
        res[h] = (f, lambda v:v)
    for h,(f,func) in CONVERT_MAP.items():
        res[h] = (f, func)
    return res
from decimal import Decimal

import pandas as pd

from entity.bank_pre_auth import BankTransType, BankTransStatus
from mapping.base import _to_decimal

SIMPLE_MAP={
        "流水ID":"flow_id",
        "门店编码":"store_code",
        "银行预授权单号":"bank_preauth_no",

    }

CONVERT_MAP={
        "交易时间":("transaction_time",lambda v:pd.to_datetime(v)),
        "冻结/完成金额":("frozen_amount",lambda v:_to_decimal(v)),
        "操作类型":("operation_type",lambda v:BankTransType(v.strip())),
        "实际结算金额":("actual_settlement_amount",lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
        "手续费":("handling_fee",lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
        "交易状态":("transaction_status",lambda v:BankTransStatus(v)),
        "对应PMS押金ID": ("matched_pms_deposit_id", lambda v: None if pd.isna(v) else str(v))
    }
def build_mapping():
    res = {}
    for h,f in SIMPLE_MAP.items():
        res[h] = (f, lambda v:v)
    for h,(f,func) in CONVERT_MAP.items():
        res[h] = (f, func)
    return res
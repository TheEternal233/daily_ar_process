from decimal import Decimal
import pandas as pd
from entity.ota_settle import OrderSettleStatus
from mapping.base import _to_decimal

SIMPLE_MAP = {
    "飞猪订单号": "platform_order_id",
    "入住人": "guest_name",
    "房型": "room_type_name",
    "结算类型": "settle_period",
}

CONVERT_MAP = {
    "入住日期": ("checkin_date", lambda v: pd.to_datetime(v).date()),
    "离店日期": ("checkout_date", lambda v: pd.to_datetime(v).date()),
    "售价总额": ("guest_sale_amount", lambda v: _to_decimal(v)),
    "酒店结算底价": ("base_settle_amount", lambda v: _to_decimal(v)),
    "佣金": ("platform_commission", lambda v: _to_decimal(v)),
    "营销优惠": ("platform_subsidy", lambda v: _to_decimal(v)),
    "退款": ("refund_amount", lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
    "奖励金": ("reward_bonus", lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
    "最终分账金额": ("hotel_real_income", lambda v: _to_decimal(v)),
    "结算类型": ("settle_status", lambda v: OrderSettleStatus(v.strip())),
}


def build_mapping():
    res = {}
    for header, field in SIMPLE_MAP.items():
        res[header] = (field, lambda val: val if pd.notna(val) else None)
    for header, (field, conv_func) in CONVERT_MAP.items():
        res[header] = (field, conv_func)
    return res
from decimal import Decimal
import pandas as pd
from entity.ota_settle import OrderSettleStatus
from mapping.base import _to_decimal

SIMPLE_MAP = {
    "美团订单ID": "platform_order_id",
    "联系人": "guest_name",
    "房型名称": "room_type_name",
    "账期编号": "settle_period",
}

CONVERT_MAP = {
    "入住时间": ("checkin_date", lambda v: pd.to_datetime(v).date()),
    "离店时间": ("checkout_date", lambda v: pd.to_datetime(v).date()),
    "售卖总价(客人支付)": ("guest_sale_amount", lambda v: _to_decimal(v)),
    "结算房价": ("base_settle_amount", lambda v: _to_decimal(v)),
    "平台服务费": ("platform_commission", lambda v: _to_decimal(v)),
    "营销分摊": ("platform_subsidy", lambda v: _to_decimal(v)),
    "退款金额": ("refund_amount", lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
    "奖励金": ("reward_bonus", lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
    "酒店应收实结": ("hotel_real_income", lambda v: _to_decimal(v)),
    "订单状态": ("settle_status", lambda v: OrderSettleStatus(v.strip())),
}


def build_mapping():
    res = {}
    for header, field in SIMPLE_MAP.items():
        res[header] = (field, lambda val: val if pd.notna(val) else None)
    for header, (field, conv_func) in CONVERT_MAP.items():
        res[header] = (field, conv_func)
    return res
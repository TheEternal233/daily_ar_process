from datetime import datetime
from decimal import Decimal

import pandas as pd

from entity.ota_settle import OrderSettleStatus
from mapping.base import _to_decimal
STATUS_TRANSLATE = {
    "已离店结算": OrderSettleStatus.NORMAL,
    "正常结算": OrderSettleStatus.NORMAL,
    "待结算": OrderSettleStatus.NORMAL,
    "已结算": OrderSettleStatus.NORMAL,
    "全额退款": OrderSettleStatus.FULL_REFUND,
    "已退款": OrderSettleStatus.FULL_REFUND,
    "全额取消": OrderSettleStatus.FULL_REFUND,
    "部分退款": OrderSettleStatus.PART_REFUND,
    "NO_SHOW": OrderSettleStatus.NO_SHOW,
    "NoShow未入住": OrderSettleStatus.NO_SHOW,
    "未入住": OrderSettleStatus.NO_SHOW,
    "取消订单": OrderSettleStatus.CANCEL,
    "已取消": OrderSettleStatus.CANCEL,
}
SIMPLE_MAP={
    "订单号":"platform_order_id",
    "酒店确认号":"hotel_confirm_id",
    "客人姓名":"guest_name",
    "房型":"room_type_name",
    "结算账期":"settle_period",
}



CONVERT_MAP={
    "入住日期":("checkin_date",lambda v:pd.to_datetime(v).date()),
    "离店日期":("checkout_date",lambda v:pd.to_datetime(v).date()),
    #"间夜":("night_count",lambda v:int(v) if pd.notna(v) else 0),
    "客人实付总额(售价)":("guest_sale_amount",lambda v: _to_decimal(v)),
    "房费基数":("base_settle_amount",lambda v: _to_decimal(v)),
    "平台佣金":("platform_commission",lambda v: _to_decimal(v)),
    "平台补贴/活动扣减": ("platform_subsidy", lambda v: _to_decimal(v)),
    "退款金额": ("refund_amount", lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
    "奖励金": ("reward_bonus", lambda v: _to_decimal(v) if pd.notna(v) else Decimal(0)),
    "酒店实收金额": ("hotel_real_income", lambda v: _to_decimal(v)),
    "订单状态": ("settle_status", lambda v: STATUS_TRANSLATE.get(v.strip(), None)),

}
def build_mapping():
    res = {}
    # 简单字段合并
    for header, field in SIMPLE_MAP.items():
        res[header] = (field, lambda val: val if pd.notna(val) else None)
    # 转换字段合并
    for header, (field, conv_func) in CONVERT_MAP.items():
        res[header] = (field, conv_func)
    return res


















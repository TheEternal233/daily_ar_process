from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict
from pydantic import BaseModel, Field, model_validator


class OTAPlatform(str, Enum):
    CTrip = "ctrip"
    Meituan = "meituan"
    Fliggy = "fliggy"


class OrderSettleStatus(str, Enum):
    # 统一用英文常量，中文展示交给前端/文档，mapping做中文翻译
    NORMAL = "normal"
    FULL_REFUND = "full_refund"
    PART_REFUND = "part_refund"
    NO_SHOW = "noshow"
    CANCEL = "cancel"


class OTAStandardOrder(BaseModel):
    """OTA平台结算单统一标准实体"""
    # 基础标识
    platform: OTAPlatform = Field(..., title="平台类型")
    platform_order_id: str = Field(..., title="平台订单号")
    hotel_confirm_id: Optional[str] = Field(None, title="酒店确认号（仅携程）")

    # 入住信息
    guest_name: Optional[str] = Field(None, title="客人姓名")
    room_type_name: Optional[str] = Field(None, title="房型名称")
    checkin_date: date = Field(..., title="入住日期")
    checkout_date: date = Field(..., title="离店日期")
    # 先给默认值绕过初始化必填校验，后置自动覆盖
    night_count: int = Field(0, title="间夜数")

    # 财务金额核心
    guest_sale_amount: Decimal = Field(..., title="客人实付售价总额")
    base_settle_amount: Decimal = Field(..., title="结算底价/房费基数")
    platform_commission: Decimal = Field(..., title="平台佣金/服务费")
    platform_subsidy: Decimal = Field(..., title="平台补贴/营销分摊")
    refund_amount: Decimal = Field(Decimal(0), title="退款总金额")
    reward_bonus: Decimal = Field(Decimal(0), title="平台奖励金")
    hotel_real_income: Decimal = Field(..., title="酒店当期实收金额")

    # 结算状态
    settle_status: OrderSettleStatus = Field(..., title="订单结算状态")
    settle_period: Optional[str] = Field(None, title="账期")

    # 溯源字段
    source_file_name: str = Field(..., title="原始文件名")
    source_raw_row: Optional[Dict] = Field(None, title="原始行数据")

    # 实例创建完成后自动计算真实间夜
    @model_validator(mode="after")
    def calc_night_count(self):
        delta = self.checkout_date - self.checkin_date
        # 防止入住晚于离店出现负数间夜
        self.night_count = delta.days if delta.days > 0 else 1
        return self

    model_config = {"extra": "ignore","use_enum_values": True }
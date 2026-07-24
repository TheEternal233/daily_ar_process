from decimal import Decimal
from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel
from typing import List

# 导入自己的工具、实体
from entity.ota_settle import OTAStandardOrder, OTAPlatform
from parsers.ota_parser import parse_ota_excel

from utils.excel_exporter import build_reconcile_excel, get_excel_response

# 1. 创建路由实例，统一前缀+标签
router = APIRouter(
    prefix="/api/ota",
    tags=["OTA结算账单解析"]
)

# 2. 定义接口返回DTO
class OtaParseResponse(BaseModel):
    success: bool
    platform: OTAPlatform
    total_count: int
    total_real_income: Decimal
    data: List[dict]
    error_list: List[dict]

# 3. 上传解析接口
@router.post("/export_result")
async def export_ota_result(file: UploadFile = File(...)):
    entity_list, error_rows, _ = await parse_ota_excel(file)

    # 英文枚举 → 展示中文映射
    status_mapping = {
        "normal": "正常结算",
        "full_refund": "全额退款",
        "part_refund": "部分退款",
        "noshow": "未入住",
        "cancel": "取消订单"
    }
    platform_mapping = {
        "ctrip": "携程",
        "meituan": "美团",
        "fliggy": "飞猪"
    }

    write_off_list = []
    for item in entity_list:
        data = item.model_dump()
        # 替换为中文文本
        data["settle_status"] = status_mapping.get(data["settle_status"], data["settle_status"])
        data["platform"] = platform_mapping.get(data["platform"], data["platform"])
        write_off_list.append(data)

    buffer = build_reconcile_excel(
        write_off_list=write_off_list,
        pending_list=[],
        error_list=error_rows
    )
    return get_excel_response(buffer, filename="OTA结算解析明细.xlsx")
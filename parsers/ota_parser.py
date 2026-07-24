from typing import Tuple, List
from fastapi import UploadFile

from entity.ota_settle import OTAStandardOrder, OTAPlatform
from utils.detect_ota_sheet_type import detect_ota_sheet_type
from utils.excel_loder import ExcelLoder

excel_loader = ExcelLoder()


async def parse_ota_excel(upload_file: UploadFile) -> Tuple[List[OTAStandardOrder], List[dict], str]:
    """
    对外统一OTA解析入口
    :return: 实体列表, 错误行列表, 平台sheet_type
    """
    # 1. 先临时读取表头识别平台
    import tempfile
    import os
    suffix = os.path.splitext(upload_file.filename)[1].lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await upload_file.read())
        tmp_path = tmp.name
    try:
        df_temp = excel_loader.load_table_excel(tmp_path)
        sheet_type = detect_ota_sheet_type(df_temp)
    finally:
        os.unlink(tmp_path)
        await upload_file.seek(0)

    # 平台映射
    sheet_2_platform = {
        "ota_ctrip": OTAPlatform.CTrip,
        "ota_meituan": OTAPlatform.Meituan,
        "ota_fliggy": OTAPlatform.Fliggy
    }
    current_platform = sheet_2_platform[sheet_type]

    # 组装需要注入的扩展字段
    extra = {
        "platform": current_platform,
        "source_file_name": upload_file.filename,
        "source_raw_row": None  # 先填空，实体允许Optional
    }

    # 2. 调用通用解析器，传入扩展字段
    entity_list, error_rows = await excel_loader.parse_to_entity(
        upload_file=upload_file,
        sheet_type=sheet_type,
        entity_cls=OTAStandardOrder,
        extra_fields=extra
    )

    return entity_list, error_rows, sheet_type
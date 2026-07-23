import io
import os
from datetime import datetime, timedelta
from dataclasses import asdict
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List

import pandas as pd
from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from fastapi.responses import StreamingResponse

from cleaners.clean_nan_inf import clean_nan_inf
from entity.PmsTransaction import PmsTransaction, PMSTransactionType
from service.charge_off_classifier import classify_batch
from mapping.mapping_factory import get_field_mapping

# ── 上传文件大小限制：10MB ──
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB

router = APIRouter(prefix="/charge-off", tags=["挂账自动分类"])


def _asdict_enum_safe(obj: Any) -> Dict[str, Any]:
    """
    asdict 的安全封装：将 Enum 字段输出为 value 字符串，
    避免 JSON 序列化 Enum 对象时报错。
    """
    if hasattr(obj, "__dataclass_fields__"):
        result = {}
        for field_name, field_def in obj.__dataclass_fields__.items():
            value = getattr(obj, field_name)
            if isinstance(value, Enum):
                result[field_name] = value.value
            elif isinstance(value, datetime):
                result[field_name] = value.isoformat()
            elif isinstance(value, Decimal):
                # Decimal 转为字符串，避免 JSON 精度丢失
                result[field_name] = str(value)
            else:
                result[field_name] = value
        return result
    return asdict(obj)


@router.post("/classify")
async def charge_off_classify(
    file: UploadFile = File(..., description="PMS交易记录Excel"),
    classification_date: str = Query(
        None,
        description="分类归属日期，格式：YYYY-MM-DD，默认当天"
    ),
    export: bool = Query(False, description="true=下载分类结果Excel，false=返回JSON预览")
):
    """
    挂账自动分类接口

    接收 PMS 交易记录 Excel 文件，按当日交易时间区间筛选挂账交易，
    自动分类到对应会计科目，返回分类结果。

    TODO: 幂等控制 —— transaction_no + classification_date 防重复上传，本次不实现。
    """

    # ── 1. 文件格式校验 ──
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名为空，请上传有效文件")

    suffix = os.path.splitext(file.filename)[1].lower()
    if suffix not in [".xlsx", ".xls", ".csv"]:
        raise HTTPException(status_code=400, detail="文件格式错误，仅支持 csv, xlsx, xls")

    # ── 2. 解析分类日期，计算当日时间区间 ──
    if classification_date:
        try:
            cls_date = datetime.strptime(classification_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    else:
        cls_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # 当日时间区间：00:00:00 ~ 23:59:59
    start_time = cls_date
    end_time = cls_date + timedelta(days=1) - timedelta(seconds=1)

    # ── 3. 读取文件内容到内存（BytesIO），限制文件大小 ──
    file_content = await file.read()

    if len(file_content) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"上传文件过大，当前大小 {len(file_content) / 1024 / 1024:.1f}MB，最大允许 {MAX_UPLOAD_SIZE / 1024 / 1024:.0f}MB"
        )

    if len(file_content) == 0:
        raise HTTPException(status_code=400, detail="上传文件为空")

    # ── 4. 使用 BytesIO 内存流读取文件（不落盘，兼容 Windows） ──
    try:
        if suffix == ".csv":
            df = pd.read_csv(io.BytesIO(file_content))
        else:
            df = pd.read_excel(io.BytesIO(file_content))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件解析失败：{str(e)}")

    if df.empty:
        raise HTTPException(status_code=400, detail="上传文件中无有效数据行")

    # ── 5. 校验必要列 ──
    mapping = get_field_mapping("pms_transaction")
    required_headers = list(mapping.keys())
    missing_cols = [col for col in required_headers if col not in df.columns]
    if missing_cols:
        raise HTTPException(status_code=400, detail=f"Excel缺少必要列：{','.join(missing_cols)}")

    # ── 6. 逐行映射转换，逐行捕获异常，单行错误不中断整个任务 ──
    tx_list: List[PmsTransaction] = []
    fail_list: List[Dict[str, Any]] = []

    for row_idx, (_, row) in enumerate(df.iterrows()):
        try:
            item: Dict[str, Any] = {}
            for excel_header, (entity_field, convert_func) in mapping.items():
                raw_val = row[excel_header]
                item[entity_field] = convert_func(raw_val)

            # transaction_no 关键字段非空校验
            txn_no = item.get("transaction_no")
            if txn_no is None or (isinstance(txn_no, str) and txn_no.strip() == "") or (isinstance(txn_no, float) and pd.isna(txn_no)):
                fail_list.append({
                    "transaction": {"row_index": row_idx, "raw_data": row.to_dict()},
                    "reason": "transaction_no（交易流水号）为空或缺失，无法分类"
                })
                continue

            tx = PmsTransaction(**item)
            tx_list.append(tx)

        except (ValueError, TypeError, KeyError) as e:
            # 枚举实例化异常、类型转换异常、映射 KeyError
            fail_list.append({
                "transaction": {"row_index": row_idx, "raw_data": row.to_dict()},
                "reason": f"第 {row_idx + 2} 行数据解析失败：{str(e)}"
            })

    # ── 7. 前置过滤：只保留 transaction_type = 挂账(CHARGE_OFF) 的交易 ──
    charge_off_list: List[PmsTransaction] = []
    for tx in tx_list:
        if tx.transaction_type == PMSTransactionType.CHARGE_OFF:
            charge_off_list.append(tx)
        else:
            fail_list.append({
                "transaction": tx,
                "reason": f"交易类型不是挂账，当前为：{tx.transaction_type.value}"
            })

    if not charge_off_list:
        # 没有挂账交易，直接返回
        summary = {
            "total": len(tx_list) + len(fail_list),
            "success": 0,
            "fail": len(fail_list),
            "category_stats": {},
        }
        if export:
            return _build_export_response([], fail_list, summary, cls_date)
        return clean_nan_inf({
            "code": 200,
            "msg": "无挂账交易需要分类",
            "data": {
                "classification_date": cls_date.strftime("%Y-%m-%d"),
                "summary": summary,
                "success_list": [],
                "fail_list": [
                    {"transaction_no": _safe_get_txn(f["transaction"]), "reason": f["reason"]}
                    for f in fail_list
                ],
                "success_preview": [],
                "fail_preview": [
                    {"transaction_no": _safe_get_txn(f["transaction"]), "reason": f["reason"]}
                    for f in fail_list[:5]
                ],
            }
        })

    # ── 8. 执行分类，传入当日时间区间 ──
    try:
        result = classify_batch(
            charge_off_list,
            classification_date=cls_date,
            start_time=start_time,
            end_time=end_time,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分类执行失败：{str(e)}")

    # 合并前置过滤的 fail_list 到分类结果中
    result["fail_list"].extend(fail_list)
    result["summary"]["total"] += len(fail_list)
    result["summary"]["fail"] += len(fail_list)

    # ── 9. 导出分支 ──
    if export:
        return _build_export_response(
            result["success_list"],
            result["fail_list"],
            result["summary"],
            cls_date,
        )

    # ── 10. JSON 预览返回 ──
    return clean_nan_inf({
        "code": 200,
        "msg": "挂账自动分类完成",
        "data": {
            "classification_date": cls_date.strftime("%Y-%m-%d"),
            "summary": result["summary"],
            "success_list": [_asdict_enum_safe(c) for c in result["success_list"]],
            "fail_list": [
                {
                    "transaction": _safe_tx_dict(f["transaction"]),
                    "reason": f["reason"]
                }
                for f in result["fail_list"]
            ],
            "success_preview": [_asdict_enum_safe(c) for c in result["success_list"][:5]],
            "fail_preview": [
                {"transaction_no": _safe_get_txn(f["transaction"]), "reason": f["reason"]}
                for f in result["fail_list"][:5]
            ],
        }
    })


def _safe_get_txn(tx_obj: Any) -> str:
    """安全获取 transaction_no，兼容 PmsTransaction 和 dict 两种格式"""
    if hasattr(tx_obj, "transaction_no"):
        return str(tx_obj.transaction_no) if tx_obj.transaction_no is not None else ""
    if isinstance(tx_obj, dict):
        return str(tx_obj.get("transaction_no", ""))
    return ""


def _safe_tx_dict(tx_obj: Any) -> Dict[str, Any]:
    """安全将 transaction 转为 dict，Enum 输出 value"""
    if hasattr(tx_obj, "__dataclass_fields__"):
        return _asdict_enum_safe(tx_obj)
    if isinstance(tx_obj, dict):
        return tx_obj
    return {"raw": str(tx_obj)}


def _build_export_response(
    success_list: List[Any],
    fail_list: List[Dict[str, Any]],
    summary: Dict[str, Any],
    cls_date: datetime,
) -> StreamingResponse:
    """构建 Excel 导出响应"""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # 分类成功 sheet
        if success_list:
            success_data = []
            for c in success_list:
                success_data.append({
                    "交易流水号": c.transaction_no,
                    "酒店编码": c.hotel_code,
                    "挂账金额": c.amount,                        # 保留 Decimal，不转 float
                    "客人名称": c.guest_name or "",
                    "分类结果": c.category.value,
                    "会计科目编码": c.subject_code,
                    "协议编号": c.agreement_no or "",
                    "分类日期": c.classification_date.strftime("%Y-%m-%d"),
                    "自动分类": "是" if c.auto_classified else "否",
                })
            pd.DataFrame(success_data).to_excel(writer, sheet_name="分类成功", index=False)

        # 分类失败 sheet
        if fail_list:
            fail_data = []
            for f in fail_list:
                tx = f["transaction"]
                fail_data.append({
                    "交易流水号": _safe_get_txn(tx),
                    "酒店编码": getattr(tx, "hotel_code", "") if hasattr(tx, "hotel_code") else "",
                    "交易类型": (
                        tx.transaction_type.value if hasattr(tx, "transaction_type") and hasattr(tx.transaction_type, "value") else ""
                    ),
                    "客源类型": (
                        tx.customer_source_type.value if hasattr(tx, "customer_source_type") and hasattr(tx.customer_source_type, "value") else ""
                    ),
                    "金额": getattr(tx, "amount", "") if hasattr(tx, "amount") else "",  # Decimal 保留
                    "失败原因": f["reason"],
                })
            pd.DataFrame(fail_data).to_excel(writer, sheet_name="分类失败", index=False)

        # 汇总 sheet
        summary_data = {
            "总记录数": summary["total"],
            "分类成功": summary["success"],
            "分类失败": summary["fail"],
        }
        summary_data.update(summary["category_stats"])
        pd.DataFrame([summary_data]).to_excel(writer, sheet_name="汇总", index=False)

    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=charge_off_{cls_date.strftime('%Y%m%d')}.xlsx"
        }
    )
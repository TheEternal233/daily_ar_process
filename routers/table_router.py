import os
import tempfile
from urllib import request
from entity.bank_pre_auth import  BankPreAuthFlow as BankPreAuth
from fastapi import APIRouter, UploadFile, File, Query

from cleaners.clean_nan_inf import clean_nan_inf
from entity.pms_deposit import PMSDepositTransaction
from utils.excel_loder import ExcelLoder
from mapping.mapping_factory import get_field_mapping

# 创建路由实例
router = APIRouter(prefix="/table", tags=["表格读取接口"])
excel_loder = ExcelLoder()


@router.post("/upload")
async def upload_table(
    file: UploadFile = File(...),
    sheet_type: str = Query(..., description="报表类型：bank_preauth / pms_deposit")
):
    # 获取文件名后缀校验
    filename = file.filename
    suffix = os.path.splitext(filename)[1].lower()
    allow_suffix = ['.xlsx', '.xls', '.csv']
    if suffix not in allow_suffix:
        return {
            "code": 400,
            "msg": "文件格式错误，仅支持csv,xlsx,xls文件"
        }

    # 写入临时文件
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmpfile:
        tmpfile.write(await file.read())
        tmp_path = tmpfile.name

    try:
        # 1. 获取对应表的映射规则
        mapping = get_field_mapping(sheet_type)
        # mapping 结构: {"Excel中文表头": ("实体字段名", 转换func)}

        # 2. 读取原始表格
        df = excel_loder.load_table_excel(tmp_path)

        # 可选校验：Excel缺少必要列直接报错（建议保留）
        required_headers = list(mapping.keys())
        missing_cols = [col for col in required_headers if col not in df.columns]
        if missing_cols:
            return {
                "code": 400,
                "msg": f"Excel缺少必要列：{','.join(missing_cols)}"
            }

        # 3. 逐行应用映射转换
        mapped_records = []
        for _, row in df.iterrows():
            item = {}
            for excel_header, (entity_field, convert_func) in mapping.items():
                raw_val = row[excel_header]
                item[entity_field] = convert_func(raw_val)
            mapped_records.append(item)

        result = {
            "code": 200,
            "msg": "success",
            "data": {
                "filename": filename,
                "sheet_type": sheet_type,
                "total_rows": len(mapped_records),
                # 返回转换后的字段名列表
                "entity_columns": [v[0] for _, v in mapping.items()],
                "preview": mapped_records[:5]  # 返回转换后前5条预览
            }
        }
        return clean_nan_inf(result)

    except KeyError as e:
        return {
            "code": 400,
            "msg": f"不存在该报表类型配置：{sheet_type}"
        }
    except Exception as e:
        return {
            "code": 500,
            "msg": f'读取表格或字段转换失败：{str(e)}',
        }
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
            
            
@router.post("/deposit_reconcile")
async def deposit_reconcile(
    bank_file: UploadFile = File(..., description="银行预授权Excel"),
    pms_file: UploadFile = File(..., description="PMS押金Excel")):
    # ===== 第一步：调用通用方法，分别解析两张表 =====
    try:
        # 解析银行预授权表格
        bank_list, bank_error = await excel_loder.parse_to_entity(
            upload_file=bank_file,
            sheet_type="bank_pre_auth",
            entity_cls=BankPreAuth
        )
        # 解析PMS押金表格
        pms_list, pms_error = await excel_loder.parse_to_entity(
            upload_file=pms_file,
            sheet_type="pms_deposit",
            entity_cls=PMSDepositTransaction
        )
    except ValueError as e:
        return {"code": 400, "msg": str(e)}
    except Exception as e:
        return {"code": 500, "msg": f"文件解析失败：{str(e)}"}

    # 第二步，构建PMS押金索引 key=关联银行预授权单号
    pms_index={p.related_bank_preauth_no: p for p in pms_list}
    # 收集所有pms所在的银行单号
    all_pms_bank_no=set(pms_index.keys())
    # 记录匹配成功的银行单号，用来区分单边
    matched_bank_no=set()

    matched_pairs=[] #成功配对
    bank_only=[]
    conflict_pairs=[] #配对成功但基础校验冲突

    # 遍历所有银行流水，执行匹配
    for bank_row in bank_list:
        bank_no=bank_row.bank_preauth_no
        # 在PMS所索引查找
        if bank_no in pms_index:
            pms_row=pms_index[bank_no]
            #基础校验：同一条单号，门店编码必须一致
            if bank_row.store_code!=pms_row.store_code:
                conflict_pairs.append({
                    "bank":bank_row.model_dump(),
                    "pms":pms_row.model_dump(),
                    "err_msg": f"门店不匹配：银行门店{bank_row.store_code}，PMS门店{pms_row.store_code}",
                })
            else:
                matched_pairs.append((bank_row,pms_row))
                matched_bank_no.add(bank_no)
        else:
            # PMS找不到对应记录->银行单边待匹配
            bank_only.append(bank_row.model_dump())

    # 筛选pms单边
    pms_only=[]
    for pms_row in pms_list:
        if pms_row.related_bank_preauth_no not in matched_bank_no:
            pms_only.append(pms_row.model_dump())
    return clean_nan_inf({
        "code": 200,
        "msg": "解析与单据匹配完成",
        "data": {
            "bank_count": len(bank_list),
            "pms_count": len(pms_list),
            "matched_count": len(matched_pairs),
            "bank_only_count": len(bank_only),
            "pms_only_count": len(pms_only),
            "conflict_count": len(conflict_pairs),
            "sample_matched": [{"bank":b.model_dump(),"pms":p.model_dump()} for b,p in matched_pairs[:3]],
            "bank_only_sample": bank_only[:3],
            "pms_only_sample": pms_only[:3],
            "conflict_sample": conflict_pairs[:3],
            "bank_parse_error": bank_error,
            "pms_parse_error": pms_error
        }
    })





















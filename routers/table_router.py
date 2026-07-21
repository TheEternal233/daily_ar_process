import code
import os
import tempfile
from fastapi import APIRouter, UploadFile, File

from utils.excel_loder import ExcelLoder





#创建路由实例
router=APIRouter(prefix="/table",tags=["表格读取接口"])
excel_loder=ExcelLoder()

@router.post("/upload")
async def upload_table(file: UploadFile = File(...)):
    # 获取文件名后缀校验
    filename=file.filename
    suffix=os.path.splitext(filename)[1].lower()
    allow_suffix=['.xlsx','.xls','.csv']
    if suffix not in allow_suffix:
        return {
            code:400,
            "msg":"文件格式错误，仅支持csv,xlsx,xls文件"

        }

    # 写入临时文件
    with tempfile.NamedTemporaryFile(delete=False,suffix=suffix) as tmpfile:
        tmpfile.write(await file.read())
        tmp_path=tmpfile.name

    try:
        df=excel_loder.load_table_excel((tmp_path))
        result = {
            "code":200,
            "msg":"success",
            "data":{
                "filename":filename,
                "total_rows": len(df),
                "total_cols": df.shape[1],
                "columns": list(df.columns),
                "preview": df.head(5).to_dict("records")
            }
        }
        return result
    except Exception as e:
        return {
            "code":500,
            "msg": f'读取表格失败{str(e)}',
        }
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)





























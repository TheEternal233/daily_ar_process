from io import BytesIO
import pandas as pd
from urllib.parse import quote
from fastapi.responses import StreamingResponse


def build_reconcile_excel(write_off_list, pending_list, error_list):
    output = BytesIO()
    df_write = pd.DataFrame(write_off_list)
    df_pending = pd.DataFrame(pending_list)
    df_error = pd.DataFrame(error_list)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_write.to_excel(writer, sheet_name="成功冲销入账", index=False)
        df_pending.to_excel(writer, sheet_name="待匹配单据", index=False)
        df_error.to_excel(writer, sheet_name="异常单据", index=False)

    output.seek(0)
    return output


def get_excel_response(buffer, filename="冲销结果.xlsx"):

    encoded_filename = quote(filename)

    headers = {
        "Content-Disposition": (
            f'attachment; '
            f'filename="report.xlsx"; '  
            f"filename*=utf-8''{encoded_filename}"
        )
    }

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers
    )
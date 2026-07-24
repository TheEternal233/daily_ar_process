import os.path
import tempfile
from typing import Type, List, Tuple, Optional, Dict
import pandas as pd
from fastapi import UploadFile
from pydantic import BaseModel

from mapping.mapping_factory import get_field_mapping


class ExcelLoder:
    def load_table_excel(self, file_path):
        if not os.path.exists(file_path):
            raise FileNotFoundError("File not exists")
        suffix = os.path.splitext(file_path)[1].lower()
        if suffix == '.csv':
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding='gbk')
        elif suffix in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path)
        else:
            raise ValueError('仅支持csv,xlsx,xls')

        return df

    async def parse_to_entity(
            self,
            upload_file: UploadFile,
            sheet_type: str,
            entity_cls: Type[BaseModel],
            extra_fields: Optional[Dict] = None
    ) -> Tuple[List[BaseModel], List[dict]]:
        """
        通用Excel转实体
        :param upload_file: 前端上传文件
        :param sheet_type: 报表标识 bank_pre_auth / pms_deposit / ota_ctrip
        :param entity_cls: 对应实体类
        :param extra_fields: 外部注入额外字段（如platform、source_file_name）
        :return: (成功实体列表, 失败行信息列表)
        """
        # 1. 获取映射配置
        mapping = get_field_mapping(sheet_type)
        required_headers = list(mapping.keys())

        filename = upload_file.filename
        suffix = os.path.splitext(filename)[1].lower()
        allow_suffix = ['.xlsx', '.xls', '.csv']
        if suffix not in allow_suffix:
            raise ValueError("文件格式错误，仅支持csv,xlsx,xls")

        # 2. 写入临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmpfile:
            tmpfile.write(await upload_file.read())
            tmp_path = tmpfile.name
        try:
            df = self.load_table_excel(tmp_path)
            # 校验表头完整性
            missing_cols = [col for col in required_headers if col not in df.columns]
            if missing_cols:
                raise ValueError(f"Excel缺失必要列：{','.join(missing_cols)}")

            entity_list = []
            error_rows = []

            # 3. 逐行映射转换
            for row_idx, (_, row) in enumerate(df.iterrows()):
                row_data = {}
                try:
                    # 解析Excel列映射
                    for excel_header, (entity_field, convert_func) in mapping.items():
                        raw_val = row[excel_header]
                        row_data[entity_field] = convert_func(raw_val)

                    # 注入外部扩展字段（核心新增逻辑）
                    if extra_fields is not None:
                        row_data.update(extra_fields)

                    # 实例化Pydantic实体，自动校验
                    entity = entity_cls(**row_data)
                    entity_list.append(entity)
                except Exception as e:
                    error_rows.append({
                        "row_num": row_idx + 2,  # excel行号，跳过表头
                        "row_data": row_data,
                        "err_msg": str(e)
                    })
            return entity_list, error_rows
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
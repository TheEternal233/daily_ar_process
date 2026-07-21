import os.path

import pandas as pd


class ExcelLoder:
    def load_table_excel(self,file_path):
        if not os.path.exists(file_path):
            raise FileNotFoundError("File not exists")
        suffix=os.path.splitext(file_path)[1].lower()
        if suffix=='.csv':
            try:
                df=pd.read_csv(file_path,encoding='utf-8')
            except UnicodeDecodeError:
                df=pd.read_csv(file_path,encoding='gbk')
        elif suffix in ['.xlsx','.xls']:
            df=pd.read_excel(file_path)
        else:
            raise ValueError('仅支持csv,xlsx,xls')

        return df











































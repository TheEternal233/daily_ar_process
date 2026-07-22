import math
import numpy as np

def clean_nan_inf(data):
    """递归清洗数据中numpy/pandas产生的NaN、Inf非法浮点数"""
    if isinstance(data, dict):
        return {k: clean_nan_inf(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [clean_nan_inf(item) for item in data]
    elif isinstance(data, (np.floating, float)):
        if math.isnan(data) or math.isinf(data):
            return None
    elif isinstance(data, np.ndarray):
        return clean_nan_inf(data.tolist())
    # pandas的NaT时间空值处理
    elif isinstance(data, np.datetime64) and np.isnat(data):
        return None
    return data
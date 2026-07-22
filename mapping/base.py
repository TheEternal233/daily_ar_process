from decimal import Decimal, InvalidOperation

import pandas as pd


def _to_decimal(value)->Decimal:
    """安全的将值转换为Decimal"""
    if pd.isna(value):
        return Decimal(0)
    if isinstance(value,Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation,ValueError,TypeError):
        return Decimal(0)

def _convert_datetime(v):
    dt = pd.to_datetime(v, errors="coerce")
    if pd.notna(dt):
        return dt.to_pydatetime()
    return None
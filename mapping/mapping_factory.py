import os
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Optional, Callable
from enum import Enum

import pandas as pd
from pydantic import BaseModel, Field, ValidationError

from entity.bank_pre_auth import BankTransType, BankTransStatus
from mapping.base import _to_decimal

from mapping.bank_pre_auth_mapping import build_mapping as build_bank_map
from mapping.pms_deposit_mapping import build_mapping as build_pms_deposit_map
from mapping.pms_transaction_mapping import build_mapping as build_pms_transaction_map
from mapping.charge_off_classification_mapping import build_mapping as build_charge_off_classification_map
from mapping.ota_ctrip_mapping import build_mapping as build_ctrip_map
from mapping.ota_meituan_mapping import build_mapping as build_meituan_map
from mapping.ota_fliggy_mapping import build_mapping as build_fliggy_map
MAPPING_REGISTRY = {
    "bank_pre_auth": build_bank_map,
    "pms_deposit":build_pms_deposit_map,
    "pms_transaction":build_pms_transaction_map,
    "charge_off_classification":build_charge_off_classification_map,
    "ota_ctrip":build_ctrip_map,
    "ota_meituan": build_meituan_map,
    "ota_fliggy": build_fliggy_map,
}

def get_field_mapping(sheet_key: str):
    if sheet_key not in MAPPING_REGISTRY:
        raise KeyError(f"未注册报表映射 {sheet_key}")
    builder = MAPPING_REGISTRY[sheet_key]
    return builder()





























import pandas as pd


def detect_ota_sheet_type(df:pd.DataFrame)->str:
    """
    读取Excel表头，自动识别OTA账单类型
    :param df:
    :return: ota_ctrip / ota_meituan / ota_fliggy
    """

    headers=set(df.columns.tolist())

    if "酒店确认号" in headers:
        return "ota_ctrip"
    elif "美团订单ID" in headers:
        return "ota_meituan"
    elif "飞猪订单号" in headers:
        return "ota_fliggy"
    else:
        raise ValueError("无法识别OTA账单，非携程/美团/飞猪结算单")

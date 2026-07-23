from datetime import datetime
from decimal import Decimal
from typing import List, Dict, Optional

from entity.PmsTransaction import PmsTransaction, PMSTransactionType, PMSCustomerSourceType
from entity.ChargeOffClassification import ChargeOffClassification, ChargeOffCategory


SOURCE_TO_CATEGORY = {
    PMSCustomerSourceType.OTA: ChargeOffCategory.OTA,
    PMSCustomerSourceType.ENTERPRISE: ChargeOffCategory.ENTERPRISE,
    PMSCustomerSourceType.TRAVEL_AGENT: ChargeOffCategory.TRAVEL_AGENT,
    PMSCustomerSourceType.LONG_STAY: ChargeOffCategory.LONG_STAY,
}

CATEGORY_TO_SUBJECT = {
    ChargeOffCategory.OTA: "1122-01",          # 应收账款-OTA
    ChargeOffCategory.ENTERPRISE: "1122-02",   # 应收账款-企业客户
    ChargeOffCategory.TRAVEL_AGENT: "1122-03", # 应收账款-旅行社
    ChargeOffCategory.LONG_STAY: "1122-04",    # 应收账款-长住客
}


class ClassificationResult:
    """单条分类处理结果"""
    def __init__(
        self,
        success: bool,
        classification: Optional[ChargeOffClassification] = None,
        err_msg: str = "",
        raw_transaction: Optional[PmsTransaction] = None,
    ):
        self.success = success
        self.classification = classification
        self.err_msg = err_msg
        self.raw_transaction = raw_transaction


def classify_single(transaction: PmsTransaction, classification_date: datetime) -> ClassificationResult:
    """
    对单条 PMS 交易记录执行挂账自动分类

    规则：
    1. 交易类型必须是 CHARGE_OFF（挂账）—— 前置过滤已保证，此处作为安全兜底
    2. 客源类型不能是 WALK_IN（散客不允许挂账）
    3. 企业协议/旅行社必须有协议编号
    4. 按客源类型映射到分类类别和会计科目
    """
    # 规则1：只处理挂账类型（安全兜底，前置过滤已排除非挂账交易）
    if transaction.transaction_type != PMSTransactionType.CHARGE_OFF:
        return ClassificationResult(
            success=False,
            err_msg=f"交易类型不是挂账，当前为：{transaction.transaction_type.value}",
            raw_transaction=transaction,
        )

    # 规则2：散客不允许挂账
    if transaction.customer_source_type == PMSCustomerSourceType.WALK_IN:
        return ClassificationResult(
            success=False,
            err_msg="散客（WALK_IN）不允许挂账",
            raw_transaction=transaction,
        )

    # 规则3：映射分类类别
    category = SOURCE_TO_CATEGORY.get(transaction.customer_source_type)
    if category is None:
        return ClassificationResult(
            success=False,
            err_msg=f"未知的客源类型：{transaction.customer_source_type.value}",
            raw_transaction=transaction,
        )

    # 规则4：企业协议/旅行社必须有协议编号
    if category in (ChargeOffCategory.ENTERPRISE, ChargeOffCategory.TRAVEL_AGENT):
        if not transaction.agreement_no:
            return ClassificationResult(
                success=False,
                err_msg=f"{category.value} 挂账必须提供协议编号",
                raw_transaction=transaction,
            )

    # 获取会计科目编码
    subject_code = CATEGORY_TO_SUBJECT.get(category, "1122-99")  # 默认其他应收

    # 构建分类结果
    classification = ChargeOffClassification(
        transaction_no=transaction.transaction_no,
        hotel_code=transaction.hotel_code,
        amount=transaction.amount,
        guest_name=transaction.guest_name,
        category=category,
        subject_code=subject_code,
        agreement_no=transaction.agreement_no,
        classification_date=classification_date,
        auto_classified=True,
        create_at=datetime.now(),
    )

    return ClassificationResult(success=True, classification=classification)


def classify_batch(
    transactions: List[PmsTransaction],
    classification_date: Optional[datetime] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
) -> Dict[str, List]:
    """
    批量执行挂账自动分类

    Args:
        transactions: 待分类的 PMS 交易记录列表（已前置过滤，仅含挂账类型）
        classification_date: 分类归属日期
        start_time: 当日起始时间（筛选 transaction_time >= start_time）
        end_time:   当日截止时间（筛选 transaction_time <= end_time）
    """
    if classification_date is None:
        classification_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    success_list: List[ChargeOffClassification] = []
    fail_list: List[Dict] = []
    category_stats: Dict[str, int] = {}

    for tx in transactions:
        if start_time is not None and end_time is not None:
            if tx.transaction_time is None:
                fail_list.append({
                    "transaction": tx,
                    "reason": "交易时间（transaction_time）为空，无法判断是否属于当日挂账",
                })
                continue
            if tx.transaction_time < start_time or tx.transaction_time > end_time:
                fail_list.append({
                    "transaction": tx,
                    "reason": (
                        f"交易时间 {tx.transaction_time.strftime('%Y-%m-%d %H:%M:%S')} "
                        f"不在分类日期 {classification_date.strftime('%Y-%m-%d')} 范围内"
                    ),
                })
                continue

        result = classify_single(tx, classification_date)

        if result.success and result.classification:
            success_list.append(result.classification)
            cat = result.classification.category.value
            category_stats[cat] = category_stats.get(cat, 0) + 1
        else:
            fail_list.append({
                "transaction": tx,
                "reason": result.err_msg,
            })

    return {
        "success_list": success_list,
        "fail_list": fail_list,
        "summary": {
            "total": len(transactions),
            "success": len(success_list),
            "fail": len(fail_list),
            "category_stats": category_stats,
        }
    }
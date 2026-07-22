from decimal import Decimal

from entity.bank_pre_auth import BankPreAuthFlow
from entity.deposit_write_off import WriteOffResult, DepositWriteOffRecord, WriteOffBizType
from entity.pms_deposit import PMSDepositTransaction


def build_write_off_record(bank:BankPreAuthFlow,pms:PMSDepositTransaction)->WriteOffResult:
    """冲销规则引擎"""

    # 前置基础校验
    if bank.store_code!=pms.store_code:
        return WriteOffResult(can_generate=False,err_msg="门店编码不一致，禁止生成入账记录")

    if pms.remaining_deposit<=Decimal("0"):
        return WriteOffResult(can_generate=False,err_msg="该押金已完成核销，禁止重复冲销")

    settle_amount=bank.actual_settlement_amount
    # 金额校验
    if settle_amount>pms.total_deposit_amount:
        return WriteOffResult(can_generate=False,err_msg=f"结算金额{settle_amount}大于押金总额{pms.total_deposit_amount}")


    # 业务分支判断
    op_type=bank.operation_type

    if op_type=="预授权":
        return WriteOffResult(can_generate=False,err_msg="仅资金冻结，无资金清算，不生成入账记录")
    if op_type=="撤销":
        return WriteOffResult(can_generate=False,err_msg="预授权撤销，无资金清算，不生成入账记录")
    if op_type=="完成":
        record=DepositWriteOffRecord(
            #押金转房费
            store_code=bank.store_code,
            bank_preauth_no=bank.bank_preauth_no,
            deposit_id=pms.deposit_id,
            biz_type=WriteOffBizType.TRAN_TO_ROOM_FEE,
            write_off_amount=settle_amount,
            handling_fee=bank.handling_fee,
            bank_trans_time=bank.transaction_time,
            remark="押金抵扣房费"
        )
        return WriteOffResult(can_generate=True, write_off_record=record)
    if op_type=="退款":
        # 押金退款
        record=DepositWriteOffRecord(
            store_code=bank.store_code,
            bank_preauth_no=bank.bank_preauth_no,
            deposit_id=bank.deposit_id,
            biz_type=WriteOffBizType.DEPOSIT_REFUND,
            write_off_amount=settle_amount,
            handling_fee=bank.handling_fee,
            bank_trans_time=bank.bank_transation_time,
            remark="押金原路退款"
        )
        return WriteOffResult(can_generate=True,write_off_record=record)
    return WriteOffResult(can_generate=False,err_msg=f"未知操作类型:{op_type}，无法生成入账")



























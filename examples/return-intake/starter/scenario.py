import sys

from matching import associate
from receipts import receive


def main():
    receipts, requests, links = {}, {}, {}
    print("09:15  包裹 P-101 到了，系统里还没有退货申请。")
    try:
        receive(receipts, requests, "P-101", "09:15")
    except ValueError:
        if "--baseline" not in sys.argv:
            raise
        print("旧流程拒收。当前收件记录：0 条。")
        return
    receive(receipts, requests, "P-101", "09:40")
    assert len(receipts) == 1
    print("09:40  再扫一次，收件记录仍然只有 1 条。")
    requests["R-101"] = "P-101"
    for _ in range(2):
        associate(receipts, requests, links, "P-101", "R-101")
    print("10:00  补登记申请 R-101，重复提交后仍只有 1 条关联。")
    requests["R-999"] = "P-999"
    try:
        associate(receipts, requests, links, "P-101", "R-999")
    except ValueError:
        print("10:01  误选了别人的申请，系统拒绝。")
    else:
        raise AssertionError("A mismatched return request was accepted")
    assert len(links) == 1 and links["P-101"] == "R-101"
    assert receipts["P-101"] == {"parcel": "P-101", "received_at": "09:15", "request_id": None}
    print("最终核对  首次收件时间还是 09:15，关联的是 R-101。")


if __name__ == "__main__":
    main()

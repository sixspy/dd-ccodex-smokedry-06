"""风味样还没回，就不能预填出库风味分。"""

from backend.smokehouse.lookup import require_sample
from backend.smokehouse.pending import pack

CUT_NO = 11
TITLE = "风味样未回前禁预填出库风味分"
PATH = "/api/smoke/flavorhold/prefill-outbound"


def prefill_outbound(conn, sample_code: str, outbound_score: float, *, operator: str) -> dict:
    sample = require_sample(conn, sample_code)
    returned = sample["returned_at"] is not None
    if outbound_score < 0 or outbound_score > 10:
        text = f"出库风味分{outbound_score}不在十分制里，{sample_code}不预填"
    elif not returned:
        text = f"风味样{sample_code}还没回，不能预填出库风味分"
    else:
        text = f"风味样{sample_code}已回，出库分预填仍未落写"
    return pack(
        CUT_NO,
        TITLE,
        text,
        {
            "operator": operator,
            "sample_code": sample_code,
            "run_code": sample["run_code"],
            "returned_at": sample["returned_at"],
            "returned": returned,
            "outbound_score": sample["outbound_score"],
            "proposed_score": outbound_score,
        },
        {"sample_code": sample_code, "outbound_score": outbound_score, "applied": False},
    )

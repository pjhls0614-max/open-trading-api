"""
account.py
잔고 / 보유종목 조회 모듈
"""

from dataclasses import dataclass, field
from typing import List

from api_client import APIClient
from config import Config
from logger import log


@dataclass
class Holding:
    code: str
    name: str
    quantity: int
    avg_price: float
    current_price: int
    profit_loss: int
    profit_rate: float


@dataclass
class Balance:
    cash: int                          # 예수금
    total_eval: int                    # 총 평가금액
    total_profit_loss: int             # 총 평가손익
    holdings: List[Holding] = field(default_factory=list)


def get_balance(client: APIClient, cfg: Config) -> Balance:
    """
    계좌 잔고 및 보유종목을 조회합니다.
    API 1회 호출.
    """
    data = client.get(
        path="/uapi/domestic-stock/v1/trading/inquire-balance",
        tr_id="VTTC8434R",
        params={
            "CANO": cfg.account_no,
            "ACNT_PRDT_CD": cfg.account_product_code,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "01",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "00",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        },
    )

    # 보유종목 파싱
    holdings = []
    for item in data.get("output1", []):
        qty = int(item.get("hldg_qty", 0))
        if qty <= 0:
            continue
        holdings.append(Holding(
            code=item.get("pdno", ""),
            name=item.get("prdt_name", ""),
            quantity=qty,
            avg_price=float(item.get("pchs_avg_pric", 0)),
            current_price=int(item.get("prpr", 0)),
            profit_loss=int(item.get("evlu_pfls_amt", 0)),
            profit_rate=float(item.get("evlu_pfls_rt", 0) or 0),
        ))

    # 요약 파싱
    summary = (data.get("output2") or [{}])[0]
    balance = Balance(
        cash=int(summary.get("dnca_tot_amt", 0)),
        total_eval=int(summary.get("tot_evlu_amt", 0)),
        total_profit_loss=int(summary.get("evlu_pfls_smtl_amt", 0)),
        holdings=holdings,
    )

    _log_balance(balance)
    return balance


def _log_balance(balance: Balance) -> None:
    log.info(
        "[잔고] 예수금: %s원 | 총평가: %s원 | 손익: %s원",
        f"{balance.cash:,}",
        f"{balance.total_eval:,}",
        f"{balance.total_profit_loss:,}",
    )
    if balance.holdings:
        for h in balance.holdings:
            log.info(
                "  └ %s(%s) %d주 | 평균: %s원 | 현재: %s원 | 손익: %s원 (%.2f%%)",
                h.name, h.code, h.quantity,
                f"{h.avg_price:,.0f}", f"{h.current_price:,}",
                f"{h.profit_loss:,}", h.profit_rate,
            )
    else:
        log.info("  └ 보유종목 없음")

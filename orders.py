"""
orders.py
주문 실행 모듈 (지정가 매수/매도)
- 매수: 현재가 - buy_offset
- 매도: 현재가 + sell_offset
"""

from dataclasses import dataclass
from typing import Optional

from api_client import APIClient
from config import Config
from logger import log


@dataclass
class OrderResult:
    order_no: str
    direction: str   # "buy" | "sell"
    stock_code: str
    quantity: int
    price: int


def place_buy_order(
    client: APIClient,
    cfg: Config,
    current_price: int,
) -> Optional[OrderResult]:
    """
    현재가 - buy_offset 가격으로 지정가 매수 주문.
    실패 시 None 반환 (프로그램 중단 없이 다음 루프로 계속).
    """
    order_price = _round_to_tick(current_price - cfg.buy_offset, "buy")
    log.info(
        "[매수] %s 주문 요청 | 수량: %d주 | 가격: %s원 (현재가 %s - %s)",
        cfg.stock_code, cfg.order_quantity,
        f"{order_price:,}", f"{current_price:,}", f"{cfg.buy_offset:,}",
    )
    return _place_order(client, cfg, "buy", order_price)


def place_sell_order(
    client: APIClient,
    cfg: Config,
    current_price: int,
) -> Optional[OrderResult]:
    """
    현재가 + sell_offset 가격으로 지정가 매도 주문.
    보유 수량이 없어도 주문 자체는 시도합니다 (모의투자 허용 여부에 따라 달라짐).
    """
    order_price = _round_to_tick(current_price + cfg.sell_offset, "sell")
    log.info(
        "[매도] %s 주문 요청 | 수량: %d주 | 가격: %s원 (현재가 %s + %s)",
        cfg.stock_code, cfg.order_quantity,
        f"{order_price:,}", f"{current_price:,}", f"{cfg.sell_offset:,}",
    )
    return _place_order(client, cfg, "sell", order_price)


def _place_order(
    client: APIClient,
    cfg: Config,
    direction: str,
    price: int,
) -> Optional[OrderResult]:
    """
    공통 주문 실행 함수.

    TR_ID (모의투자):
        매수: VTTC0802U
        매도: VTTC0801U

    ORD_DVSN:
        00 = 지정가
        01 = 시장가
    """
    tr_id = "VTTC0802U" if direction == "buy" else "VTTC0801U"

    try:
        data = client.post(
            path="/uapi/domestic-stock/v1/trading/order-cash",
            tr_id=tr_id,
            body={
                "CANO": cfg.account_no,
                "ACNT_PRDT_CD": cfg.account_product_code,
                "PDNO": cfg.stock_code,
                "ORD_DVSN": "01",           # 시장가
                "ORD_QTY": str(cfg.order_quantity),
                "ORD_UNPR": "0",
            },
        )
    except Exception as e:
        log.error("[%s 주문] 실패: %s", direction, e)
        return None

    output = data.get("output", {})
    result = OrderResult(
        order_no=output.get("ODNO", ""),
        direction=direction,
        stock_code=cfg.stock_code,
        quantity=cfg.order_quantity,
        price=price,
    )
    log.info(
        "[%s 주문] 접수 완료 | 주문번호: %s | 가격: %s원",
        direction, result.order_no, f"{price:,}",
    )
    return result
def _tick_size(price: int) -> int:
    """가격대별 한국거래소 호가단위(원)."""
    if price < 2_000:    return 1
    if price < 5_000:    return 5
    if price < 20_000:   return 10
    if price < 50_000:   return 50
    if price < 200_000:  return 100
    if price < 500_000:  return 500
    return 1_000


def _round_to_tick(price: int, direction: str) -> int:
    """주문가를 유효 호가단위로 맞춤. 매수는 내림, 매도는 올림."""
    tick = _tick_size(price)
    if direction == "buy":
        return (price // tick) * tick          # 내림
    return -(-price // tick) * tick            # 올림(ceil)
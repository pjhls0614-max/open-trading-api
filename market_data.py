"""
market_data.py
시세 조회 모듈
- 현재가 조회 (API 1회 호출)
"""

from api_client import APIClient
from logger import log


def get_current_price(client: APIClient, stock_code: str) -> int:
    """
    주식 현재가를 조회합니다.

    Returns
    -------
    int
        현재가 (원)
    """
    data = client.get(
        path="/uapi/domestic-stock/v1/quotations/inquire-price",
        tr_id="FHKST01010100",
        params={
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": stock_code,
        },
    )

    output = data.get("output", {})
    price = int(output.get("stck_prpr", 0))
    name = output.get("hts_kor_isnm", stock_code)
    change_rate = output.get("prdy_ctrt", "0")

    log.info(
        "[시세] %s(%s) 현재가: %s원  등락률: %s%%",
        name, stock_code, f"{price:,}", change_rate,
    )
    return price

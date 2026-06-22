"""
config.py
환경변수 로드 및 전역 상수 정의
"""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    account_no: str          # 계좌번호 앞 8자리
    app_key: str
    app_secret: str

    # KIS 모의투자 Base URL
    base_url: str = "https://openapivts.koreainvestment.com:29443"

    # 거래 대상
    stock_code: str = "005930"       # 삼성전자
    account_product_code: str = "01"

    # 주문 오프셋 (지정가)
    buy_offset: int = 1000           # 현재가 - 1000
    sell_offset: int = 1000          # 현재가 + 1000

    # 주문 수량
    order_quantity: int = 1

    # 거래 윈도우 (KST)
    trading_start: str = "09:10"
    trading_end: str = "15:30"

    # 폴링 간격 (초) - 모의투자 API 제한 고려
    poll_interval_seconds: int = 60

    # 주문 후 체결 확인 대기 (초)
    post_order_wait_seconds: int = 10

    # 토큰 캐시 파일
    token_cache_path: str = "token_cache.json"

    # HTTP 타임아웃 (초)
    request_timeout: int = 10

    # 재시도 횟수
    max_retries: int = 3
    retry_delay_seconds: int = 5


def load_config() -> Config:
    """환경변수에서 설정을 로드합니다."""
    account_no = os.environ.get("GH_ACCOUNT")
    app_key = os.environ.get("GH_APPKEY")
    app_secret = os.environ.get("GH_APPSECRET")

    missing = [k for k, v in {
        "GH_ACCOUNT": account_no,
        "GH_APPKEY": app_key,
        "GH_APPSECRET": app_secret,
    }.items() if not v]

    if missing:
        raise EnvironmentError(
            f"필수 환경변수가 설정되지 않았습니다: {', '.join(missing)}\n"
            "export GH_ACCOUNT=... GH_APPKEY=... GH_APPSECRET=... 를 먼저 실행하세요."
        )

    return Config(
        account_no=account_no,
        app_key=app_key,
        app_secret=app_secret,
    )

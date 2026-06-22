"""
trader.py
자동매매 루프 핵심 로직
- 거래 윈도우 체크 (09:10 ~ 15:30)
- 현재가 조회 → 잔고 확인 → 매수/매도 주문 → 체결 확인
- API 호출 최소화 (폴링 간격 준수)
"""

import time
from datetime import datetime, time as dtime, timezone, timedelta

# 한국 표준시 (UTC+9)
KST = timezone(timedelta(hours=9))

from api_client import APIClient
from config import Config
from logger import log
from market_data import get_current_price
from account import get_balance
from orders import place_buy_order, place_sell_order


def now_kst() -> datetime:
    """현재 시각을 KST 기준으로 반환."""
    return datetime.now(KST)


def _parse_time(t_str: str) -> dtime:
    """'HH:MM' 문자열을 time 객체로 변환."""
    h, m = t_str.split(":")
    return dtime(int(h), int(m))


def is_trading_window(cfg: Config) -> bool:
    """현재 시각이 거래 윈도우(09:10~15:30) 안에 있는지 확인. KST 기준."""
    now = now_kst().time()
    start = _parse_time(cfg.trading_start)
    end = _parse_time(cfg.trading_end)
    return start <= now <= end


def _find_holding_qty(balance, stock_code: str) -> int:
    """잔고에서 특정 종목의 보유 수량 반환. 없으면 0."""
    for h in balance.holdings:
        if h.code == stock_code:
            return h.quantity
    return 0


def run_one_cycle(client: APIClient, cfg: Config) -> None:
    """
    매매 1사이클 실행:
    1. 현재가 조회
    2. 주문 전 잔고 확인
    3. 매수 주문 (항상 시도)
    4. 매도 주문 (보유 수량 있을 때만)
    5. 주문 후 잔고 확인 (체결 여부 간접 확인)
    """
    # ── Step 1: 현재가 조회 ────────────────────────────
    current_price = get_current_price(client, cfg.stock_code)

    # ── Step 2: 주문 전 잔고 확인 ──────────────────────
    log.info("[사이클] 주문 전 잔고 확인")
    before = get_balance(client, cfg)

    # ── Step 3: 매수 주문 (항상 시도) ─────────────────
    buy_result = place_buy_order(client, cfg, current_price)

    # ── Step 4: 매도 주문 (보유 수량 있을 때만) ────────
    holding_qty = _find_holding_qty(before, cfg.stock_code)
    if holding_qty > 0:
        log.info("[사이클] 보유 수량 %d주 확인 — 매도 주문 시도", holding_qty)
        sell_result = place_sell_order(client, cfg, current_price)
    else:
        log.info("[사이클] 보유 수량 없음 — 매도 주문 건너뜀")
        sell_result = None

    # ── Step 5: 잠시 대기 후 체결 확인 ────────────────
    if buy_result or sell_result:
        log.info(
            "[사이클] %d초 대기 후 체결 확인...",
            cfg.post_order_wait_seconds,
        )
        time.sleep(cfg.post_order_wait_seconds)

        log.info("[사이클] 주문 후 잔고 확인")
        after = get_balance(client, cfg)

        _check_execution(before, after, cfg.stock_code)


def _check_execution(before, after, stock_code: str) -> None:
    """주문 전후 잔고를 비교해 체결 여부를 간접 확인."""
    def find_qty(balance, code):
        for h in balance.holdings:
            if h.code == code:
                return h.quantity
        return 0

    qty_before = find_qty(before, stock_code)
    qty_after = find_qty(after, stock_code)
    cash_diff = after.cash - before.cash

    if qty_after > qty_before:
        log.info(
            "[체결 확인] 매수 체결! 보유수량 %d → %d주 (+%d)",
            qty_before, qty_after, qty_after - qty_before,
        )
    elif qty_after < qty_before:
        log.info(
            "[체결 확인] 매도 체결! 보유수량 %d → %d주 (-%d)",
            qty_before, qty_after, qty_before - qty_after,
        )
    elif cash_diff != 0:
        log.info(
            "[체결 확인] 예수금 변화: %+s원",
            f"{cash_diff:,}",
        )
    else:
        log.info("[체결 확인] 잔고 변화 없음 — 미체결 상태 (지정가 주문 대기 중)")


def run(client: APIClient, cfg: Config) -> None:
    """
    자동매매 메인 루프.
    - 거래 윈도우 안: 주기적으로 사이클 실행
    - 거래 윈도우 밖: 대기 (장 시작 전) 또는 종료 (장 마감 후)
    """
    log.info("=" * 60)
    log.info("자동매매 시작 | 종목: %s | 거래시간: %s ~ %s",
             cfg.stock_code, cfg.trading_start, cfg.trading_end)
    log.info("매수 오프셋: -%s원 | 매도 오프셋: +%s원",
             f"{cfg.buy_offset:,}", f"{cfg.sell_offset:,}")
    log.info("폴링 간격: %d초", cfg.poll_interval_seconds)
    log.info("=" * 60)

    trading_started = False

    while True:
        now = now_kst()
        end_time = _parse_time(cfg.trading_end)

        # 거래 종료 시간 지났으면 루프 탈출
        if now.time() > end_time:
            log.info("[루프] 거래 윈도우 종료 (%s). 프로그램 종료.", cfg.trading_end)
            break

        if is_trading_window(cfg):
            if not trading_started:
                log.info("[루프] 거래 윈도우 진입 — 매매 시작")
                trading_started = True

            try:
                run_one_cycle(client, cfg)
            except Exception as e:
                log.error("[루프] 사이클 오류 (다음 루프에서 재시도): %s", e)

        else:
            # 장 시작 전 대기
            start_time = _parse_time(cfg.trading_start)
            if now.time() < start_time:
                wait_sec = (
                    datetime.combine(now.date(), start_time, tzinfo=KST) - now
                ).seconds
                log.info(
                    "[루프] 거래 시작 전 대기 중 (%s까지 약 %d분) [KST 현재: %s]",
                    cfg.trading_start, wait_sec // 60,
                    now.strftime("%H:%M:%S"),
                )

        log.info("[루프] %d초 대기 후 다음 사이클...\n", cfg.poll_interval_seconds)
        time.sleep(cfg.poll_interval_seconds)
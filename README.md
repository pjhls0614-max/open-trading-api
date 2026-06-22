# 삼성전자 자동매매 (모의투자)

한국투자증권 KIS OpenAPI를 이용한 삼성전자(005930) 자동매매 프로그램입니다.
모의투자 전용이며 웹소켓 없이 REST 폴링 방식으로 동작합니다.

---

## 파일 구조

```
samsung_auto_trader/
├── main.py          # 진입점
├── config.py        # 환경변수 로드 및 상수 정의
├── auth.py          # 토큰 발급 및 당일 캐시 관리
├── api_client.py    # 공통 HTTP 클라이언트 (재시도/타임아웃)
├── market_data.py   # 현재가 조회
├── account.py       # 잔고/보유종목 조회
├── orders.py        # 매수/매도 주문
├── trader.py        # 매매 루프 로직
├── logger.py        # 로깅 설정
├── token_cache.json # 토큰 당일 캐시 (자동 생성)
├── requirements.txt
└── README.md
```

---

## 환경변수 설정

```bash
export GH_ACCOUNT="계좌번호앞8자리"
export GH_APPKEY="발급받은앱키"
export GH_APPSECRET="발급받은앱시크릿"
```

GitHub Codespaces에서는 **Settings → Secrets → Codespaces**에서 등록하거나,
터미널에서 위 명령어를 실행하세요.

---

## 설치 및 실행

```bash
cd samsung_auto_trader
pip install -r requirements.txt
python main.py
```

---

## 매매 로직

| 단계 | 내용 |
|------|------|
| 1 | 삼성전자 현재가 조회 |
| 2 | 주문 전 잔고/보유수량 확인 및 로그 |
| 3 | 지정가 매수: 현재가 - 1,000원 |
| 4 | 지정가 매도: 현재가 + 1,000원 |
| 5 | 10초 대기 후 잔고 재확인 (체결 여부 간접 확인) |
| 6 | 60초 대기 후 반복 |

---

## 거래 윈도우

- **시작:** 09:10 AM (KST)
- **종료:** 03:30 PM (KST)
- 윈도우 밖에서는 주문하지 않고 대기 또는 자동 종료

---

## 주요 설정 (config.py)

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `buy_offset` | 1000 | 매수가 = 현재가 - 1,000원 |
| `sell_offset` | 1000 | 매도가 = 현재가 + 1,000원 |
| `order_quantity` | 1 | 주문 수량 |
| `poll_interval_seconds` | 60 | 사이클 간격 (초) |
| `post_order_wait_seconds` | 10 | 주문 후 체결 확인 대기 |
| `max_retries` | 3 | API 재시도 횟수 |

---

## 로그

- 콘솔과 `trader.log` 파일에 동시 기록
- 토큰 재사용/재발급, 현재가, 잔고, 주문, 체결 확인 등 모든 이벤트 기록

---

## 주의사항

- **모의투자 전용** — 실계좌에 사용하려면 `base_url` 및 TR_ID 변경 필요
- 모의투자 API는 요청 횟수 제한이 있어 폴링 간격을 60초로 유지
- 토큰은 당일 1회만 발급하고 `token_cache.json`에 저장하여 재사용

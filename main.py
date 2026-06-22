"""
main.py
프로그램 진입점
실행: python main.py
"""

from config import load_config
from auth import get_access_token
from api_client import APIClient
from trader import run
from logger import log


def main() -> None:
    # 1. 환경변수에서 설정 로드
    cfg = load_config()

    # 2. 토큰 발급 (당일 캐시 재사용)
    token = get_access_token(cfg)

    # 3. API 클라이언트 생성
    client = APIClient(cfg, token)

    # 4. 자동매매 루프 실행
    try:
        run(client, cfg)
    except KeyboardInterrupt:
        log.info("[메인] 사용자가 프로그램을 중단했습니다 (Ctrl+C).")
    except Exception as e:
        log.critical("[메인] 예기치 않은 오류로 종료: %s", e, exc_info=True)


if __name__ == "__main__":
    main()

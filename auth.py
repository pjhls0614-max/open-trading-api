"""
auth.py
액세스 토큰 발급 및 당일 캐시 관리
- token_cache.json에 저장하여 당일 재사용
- 날짜가 바뀌면 자동 재발급
"""

import json
import time
from datetime import date
from pathlib import Path

import requests

from config import Config
from logger import log


def _load_cache(path: str) -> dict:
    """토큰 캐시 파일 로드. 파일 없으면 빈 dict 반환."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save_cache(path: str, data: dict) -> None:
    """토큰 캐시 파일 저장."""
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_access_token(cfg: Config) -> str:
    """
    액세스 토큰을 반환합니다.
    - 오늘 날짜의 캐시가 있으면 재사용 (API 호출 없음)
    - 없거나 날짜가 다르면 새로 발급 후 캐시 저장
    """
    today = str(date.today())
    cache = _load_cache(cfg.token_cache_path)

    if cache.get("date") == today and cache.get("access_token"):
        log.info("[Auth] 캐시된 토큰 재사용 (발급일: %s)", today)
        return cache["access_token"]

    log.info("[Auth] 새 토큰 발급 요청 중...")
    token = _issue_token(cfg)

    _save_cache(cfg.token_cache_path, {"date": today, "access_token": token})
    log.info("[Auth] 토큰 발급 완료 및 캐시 저장")
    return token


def _issue_token(cfg: Config) -> str:
    """KIS API에서 토큰을 새로 발급합니다."""
    url = f"{cfg.base_url}/oauth2/tokenP"
    payload = {
        "grant_type": "client_credentials",
        "appkey": cfg.app_key,
        "appsecret": cfg.app_secret,
    }

    resp = requests.post(
        url,
        json=payload,
        headers={"content-type": "application/json"},
        timeout=cfg.request_timeout,
    )
    resp.raise_for_status()
    data = resp.json()

    token = data.get("access_token")
    if not token:
        raise RuntimeError(f"토큰 발급 실패: {data}")
    return token

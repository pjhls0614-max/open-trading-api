"""
api_client.py
KIS API 공통 HTTP 클라이언트
- 공통 헤더 생성
- POST 주문 시 hashkey 자동 발급 및 헤더 포함
- GET / POST 래퍼 (재시도 + 타임아웃 포함)
- API 응답 rt_cd 검증
"""

import time
from typing import Any

import requests

from config import Config
from logger import log


class APIError(Exception):
    """KIS API 오류"""
    pass


class APIClient:
    def __init__(self, cfg: Config, access_token: str):
        self.cfg = cfg
        self.access_token = access_token

    # ── 공통 헤더 ────────────────────────────────────────────

    def _headers(self, tr_id: str) -> dict:
        return {
            "content-type": "application/json",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.cfg.app_key,
            "appsecret": self.cfg.app_secret,
            "tr_id": tr_id,
            "custtype": "P",
        }

    # ── Hashkey 발급 (POST 주문 필수) ────────────────────────

    def _get_hashkey(self, body: dict) -> str:
        """
        주문 POST 요청에 필요한 hashkey를 발급합니다.
        hashkey 없이 주문하면 500 에러가 발생합니다.
        """
        url = f"{self.cfg.base_url}/uapi/hashkey"
        headers = {
            "content-type": "application/json",
            "appkey": self.cfg.app_key,
            "appsecret": self.cfg.app_secret,
        }
        try:
            resp = requests.post(
                url,
                json=body,
                headers=headers,
                timeout=self.cfg.request_timeout,
            )
            resp.raise_for_status()
            hashkey = resp.json().get("HASH", "")
            if not hashkey:
                log.warning("[Hashkey] 발급 응답에 HASH 값 없음 — 빈 문자열로 진행")
            return hashkey
        except Exception as e:
            log.warning("[Hashkey] 발급 실패 (주문 시도는 계속): %s", e)
            return ""

    # ── HTTP 요청 (재시도 포함) ──────────────────────────────

    def get(self, path: str, tr_id: str, params: dict) -> dict:
        url = f"{self.cfg.base_url}{path}"
        return self._request("GET", url, tr_id, params=params)

    def post(self, path: str, tr_id: str, body: dict) -> dict:
        url = f"{self.cfg.base_url}{path}"
        return self._request("POST", url, tr_id, json_body=body)

    def _request(self, method: str, url: str, tr_id: str,
                 params: dict = None, json_body: dict = None) -> dict:
        headers = self._headers(tr_id)

        # POST 주문 요청에는 hashkey 필수
        if method == "POST" and json_body is not None:
            hashkey = self._get_hashkey(json_body)
            headers["hashkey"] = hashkey

        last_exc: Exception | None = None

        for attempt in range(1, self.cfg.max_retries + 1):
            try:
                resp = requests.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    json=json_body,
                    timeout=self.cfg.request_timeout,
                )
                resp.raise_for_status()
                data: dict = resp.json()
                self._check_rt_cd(data, tr_id)
                return data

            except requests.exceptions.Timeout as e:
                log.warning("[API] 타임아웃 (시도 %d/%d) tr_id=%s", attempt, self.cfg.max_retries, tr_id)
                last_exc = e
            except requests.exceptions.HTTPError as e:
                status = e.response.status_code if e.response is not None else "?"
                log.warning("[API] HTTP 오류 %s (시도 %d/%d) tr_id=%s: %s",
                            status, attempt, self.cfg.max_retries, tr_id, e)
                last_exc = e
            except requests.exceptions.RequestException as e:
                log.warning("[API] 요청 오류 (시도 %d/%d) tr_id=%s: %s",
                            attempt, self.cfg.max_retries, tr_id, e)
                last_exc = e
            except APIError:
                raise  # 비즈니스 오류는 재시도 없이 바로 전파

            if attempt < self.cfg.max_retries:
                time.sleep(self.cfg.retry_delay_seconds)

        raise APIError(f"최대 재시도 초과 (tr_id={tr_id})") from last_exc

    @staticmethod
    def _check_rt_cd(data: dict, tr_id: str) -> None:
        """rt_cd가 '0'이 아니면 APIError 발생."""
        rt_cd = data.get("rt_cd")
        if rt_cd != "0":
            msg = data.get("msg1", "알 수 없는 오류")
            msg_cd = data.get("msg_cd", "")
            raise APIError(f"[{tr_id}] API 오류 (rt_cd={rt_cd}, msg_cd={msg_cd}): {msg}")
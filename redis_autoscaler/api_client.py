import time
import requests
from typing import Optional, Dict, Any
from .config import config

class RedisAPIError(Exception):
    pass

class RedisAPIClient:
    def __init__(self):
        self.base = config.REDIS_API_BASE
        self.headers = {
            "x-api-key": config.API_KEY or "",
            "x-api-secret-key": config.API_SECRET,
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, **kwargs) -> Dict[str, Any]:
        url = f"{self.base}{path}"
        attempts = 0
        while True:
            try:
                r = requests.request(method, url, headers=self.headers, timeout=config.REQUEST_TIMEOUT, **kwargs)
            except requests.RequestException as e:
                attempts += 1
                if attempts >= config.MAX_RETRIES:
                    raise RedisAPIError(f"Request failed: {e}") from e
                time.sleep(config.RETRY_BACKOFF_SECONDS * attempts)
                continue

            if 200 <= r.status_code < 300:
                # try parse json, else return text
                try:
                    return r.json()
                except ValueError:
                    return {"_text": r.text}
            else:
                # Non 2xx
                return {"_status": r.status_code, "_body": r.text}

    def get_databases(self, subscription_id: str):
        path = f"/subscriptions/{subscription_id}/databases"
        return self._request("GET", path)

    def get_metrics_for_up_scaling(self, subscription_id: str, database_id: str):
        path = f"/subscriptions/{subscription_id}/databases/{database_id}/metrics"
        return self._request("GET", path)

    def get_metrics_for_down_scaling(self, subscription_id: str, database_id: str):
        path = f"/subscriptions/{subscription_id}/databases/{database_id}/metrics?metricSpan=1week"
        return self._request("GET", path)

    def get_subscription(self, subscription_id: str):
        path = f"/subscriptions/{subscription_id}"
        return self._request("GET", path)

    def update_database(self, subscription_id: str, database_id: str, body: Dict[str, Any]):
        path = f"/subscriptions/{subscription_id}/databases/{database_id}"
        return self._request("PUT", path, json=body)

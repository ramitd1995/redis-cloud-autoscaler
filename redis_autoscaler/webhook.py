import requests
from .config import config
from .logger import logger

def send_webhook(payload: str):
    try:
        r = requests.post(config.WEBHOOK_URL, json={"flockml": payload})
        if not (200 <= r.status_code < 300):
            logger.info(f"Webhook returned non-2xx: {r.status_code} {r.text}")
    except Exception as e:
        logger.error(f"Failed to send message on webhook: {e}")
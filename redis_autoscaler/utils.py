import math
from datetime import datetime

def bytes_to_gb(b: float) -> float:
    return b / (1024 ** 3)


def gb_round_one_decimal(x: float) -> float:
    return math.ceil(x * 10) / 10


def now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"
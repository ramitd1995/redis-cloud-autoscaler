from .config import config

def up_scale_dataset_success_template(name: str, before: float, after: float, scaling_history: str) -> str:
    return (
        f"Operation : Redis Dataset size up scaled<br>"
        f"Redis : {name}<br>"
        f"Dataset utilization exceeded above : {int(config.SCALE_THRESHOLD_PERCENT)}%<br>"
        f"Dataset size before scaling : {before}GB<br>"
        f"Dataset size after scaling : {after}GB<br>"
        f"Scaling history : {scaling_history}<br><br>"
    )

def down_scale_dataset_success_template(name: str,current_usage, before: float, after: float) -> str:
    return (
        f"Operation : Redis Dataset size down scaled<br>"
        f"Redis : {name}<br>"
        f"Max dataset usage in a week :  {current_usage}<br>"
        f"Dataset size before scaling : {before}GB<br>"
        f"Dataset size after scaling : {after}GB<br>"
    )

def down_scale_throughput_success_template(name: str,current_throughput, before: float, after: float) -> str:
    return (
        f"Operation : Redis Throughput down scaled<br>"
        f"Redis : {name}<br>"
        f"Max throughput usage in a week :  {current_throughput}<br>"
        f"Throughput (ops/sec) before scaling : {before}<br>"
        f"Throughput (ops/sec) after scaling : {after}<br>"
    )


def api_failure_template(msg: str, extra: str = "") -> str:
    return f"Redis Cloud api failed : {msg} {extra}"


def overprovision_dataset_template(name: str, configured: float, current: float, recommendation: str) -> str:
    dataset_usage_pct = (current / configured) * 100
    return (
        f"Over provisioned : Redis Dataset<br>"
        f"Redis : {name}<br>"
        f"Dataset size configured (in GB) : {configured}<br>"
        f"Current usage (in GB) : {current}<br>"
        f"Current usage : {dataset_usage_pct:.2f}%<br>"
        f"Recommendation: {recommendation}<br><br>"
    )

def overprovision_throughput_template(name: str, configured: float, current: float, recommendation: str) -> str:
    throughput_usage_pct = (current / configured) * 100
    return (
        f"Over provisioned : Redis Throughput<br>"
        f"Redis : {name}<br>"
        f"Redis throughput configured : {configured}<br>"
        f"Current throughput (ops/sec) : {current:.2f}<br>"
        f"Current usage : {throughput_usage_pct:.2f}%<br>"
        f"Recommendation: {recommendation}<br><br>"
    )
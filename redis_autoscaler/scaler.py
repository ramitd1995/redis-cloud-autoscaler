import json
import math
from .logger import logger
from .api_client import RedisAPIClient, RedisAPIError
from .config import config
from . import payloads
from .utils import bytes_to_gb, gb_round_one_decimal
from .webhook import send_webhook
from . import templates
import time
import redis
from datetime import datetime
import pytz

client = RedisAPIClient()

def safe_get(fn, *args, **kwargs):
    """Call API function and validate response code structure. Return parsed JSON on success, else send webhook and return None."""
    try:
        resp = fn(*args, **kwargs)
    except RedisAPIError as e:
        send_webhook(templates.api_failure_template(fn.__name__,str(e)))
        logger.error(f"Redis cloud api {fn.__name__} failed : {str(e)}")
        return None

    if isinstance(resp, dict) and resp.get("_status"):
        send_webhook(templates.api_failure_template(f"{fn.__name__} status={resp['_status']}", resp.get("_body", "")))
        return None

    return resp

def find_metric_value_for_up_scale(metrics_json: dict, metric_name: str):
    for item in metrics_json.get("list", []):
        if item.get("name") == metric_name:
            data = item.get("data", [])
            if not data:
                return None
            # get average of last 5 minutes
            last = data[-1]
            return last.get("value")
    return None

def find_metric_value_for_down_scale(metrics_json: dict, metric_name: str):
    for item in metrics_json.get("list", []):
        if item.get("name") == metric_name:
            data = item.get("data", [])
            if not data:
                return None

            memory_values = [float(m["value"]) for m in data]
            throughput_values = [float(m["value"]) for m in data]

            # get max dataset or throughput reached
            max_used_dataset = max(memory_values) if memory_values else 0
            max_used_throughput = max(throughput_values) if throughput_values else 0
            usage_dict = {
                "used_dataset": max_used_dataset,
                "used_throughput": max_used_throughput
            }
            return  usage_dict
    return None


def perform_up_scale_operation():
    if config.ENABLE_UP_SCALING:
        # Step 1 : fetch redis database under subscription
        dbs_json = safe_get(client.get_databases, config.SUBSCRIPTION_ID)
        if dbs_json is None:
            return

        subscription_array = dbs_json.get("subscription") or []
        if not subscription_array:
            send_webhook(templates.api_failure_template("no subscription in response"))
            return

        databases = subscription_array[0].get("databases", [])

        for db in databases:
            databaseId = db.get("databaseId")
            name = db.get("name")
            datasetSizeInGb = db.get("datasetSizeInGb")
            throughput = None
            tm = db.get("throughputMeasurement")
            if tm:
                throughput = tm.get("value")

            if not databaseId:
                continue

            # Step 2: fetch metrics of redis database
            metrics = safe_get(client.get_metrics_for_up_scaling, config.SUBSCRIPTION_ID, databaseId)
            if metrics is None:
                continue

            mem_bytes = find_metric_value_for_up_scale(metrics, "memory-size-calculated")
            if mem_bytes is None:
                logger.error(f"metric memory-size-calculated not found for {name}")
                continue

            current_dataset_usage = bytes_to_gb(float(mem_bytes))

            # Step 3: compare with threshold
            threshold_gb = float(datasetSizeInGb) * (config.SCALE_THRESHOLD_PERCENT / 100.0)
            if current_dataset_usage >= threshold_gb:
                wait_until_subscription_gets_active()

                # Step 4: increase dataset size by SCALE_INCREMENT_PERCENT
                new_size = float(datasetSizeInGb) * (1 + config.SCALE_INCREMENT_PERCENT / 100.0)
                new_size_rounded = gb_round_one_decimal(new_size)

                if new_size_rounded>=config.CLUSTER_MODE_DATASET_LIMIT:
                    send_webhook(f"Redis {name} dataset cannot be up scaled through auto scaler as up scaling will now enable Cluster Mode on this Redis")
                    continue

                logger.info(f'Redis {name} to be scaled to {new_size_rounded}GB')
                resp = safe_get(client.update_database, config.SUBSCRIPTION_ID, databaseId, payloads.scale_dataset_payload(name,new_size_rounded))
                if resp is None:
                    continue

                if resp.get("status") != "received":
                    send_webhook(templates.api_failure_template(f"Redis dataset size scaling failed for {name} as status isn't received", str(resp)))
                    logger.error(f"Redis {name} dataset scaling failed")
                    continue

                # Step 5: send webhook success message and record metadata in redis
                send_webhook(templates.up_scale_dataset_success_template(name, datasetSizeInGb, new_size_rounded,get_last_scaled_redis_metadata(name)))
                record_scale_metadata(name,databaseId,datasetSizeInGb,throughput,new_size_rounded)
                logger.info(f'Redis {name} dataset got scaled successfully, record maintained in redis')

def perform_down_scale_operation():
    dbs_json = safe_get(client.get_databases, config.SUBSCRIPTION_ID)
    if dbs_json is None:
        return

    subscription_array = dbs_json.get("subscription") or []
    if not subscription_array:
        send_webhook(templates.api_failure_template("no subscription in response"))
        return

    databases = subscription_array[0].get("databases", [])

    for db in databases:
        wait_until_subscription_gets_active()
        databaseId = db.get("databaseId")
        name = db.get("name")
        datasetSizeInGb = float(db.get("datasetSizeInGb"))
        throughput_cfg = None
        tm = db.get("throughputMeasurement")
        if tm:
            throughput_cfg = float(tm.get("value"))

        metrics = safe_get(client.get_metrics_for_down_scaling, config.SUBSCRIPTION_ID, databaseId)
        if metrics is None:
            continue

        # minimum dataset size should be 102mb
        if (datasetSizeInGb * 1024) > 103:
            # Dataset over provisioning alerts
            used_mem_bytes = find_metric_value_for_down_scale(metrics, "memory-size-calculated").get("used_dataset")
            if used_mem_bytes is not None:
                current_dataset_usage = bytes_to_gb(float(used_mem_bytes))
                if current_dataset_usage < (datasetSizeInGb * (config.DATASET_OVERPROVISION_THRESHOLD_PERCENT / 100.0)):
                    recommended_dataset = math.ceil(current_dataset_usage * config.DATASET_RECOMMENDATION_MULTIPLIER * 10) / 10
                    recommendation = (
                        f"Dataset usage is max {current_dataset_usage:.2f}GB used out of {datasetSizeInGb:.2f}GB. "
                        f"Consider resizing Redis dataset size to {recommended_dataset}GB."
                    )
                    if recommended_dataset != datasetSizeInGb:
                        if config.ENABLE_DOWN_SCALING:
                            logger.info(f'Redis {name} dataset to be down scaled to {recommended_dataset}GB')
                            resp = safe_get(client.update_database, config.SUBSCRIPTION_ID, databaseId,
                                            payloads.scale_dataset_payload(name, recommended_dataset))
                            if resp is None:
                                continue

                            if resp.get("status") != "received":
                                send_webhook(templates.api_failure_template(
                                    f"Redis dataset down scaling failed for {name} as status isn't received",
                                    str(resp)))
                                logger.error(f"Redis {name} dataset down scaling failed")
                                continue

                            send_webhook(templates.down_scale_dataset_success_template(name, round(current_dataset_usage, 2), datasetSizeInGb, recommended_dataset))
                            logger.info(f'Redis {name} dataset got down scaled successfully')
                        elif config.ENABLE_OVER_PROVISION_ALERTS:
                            send_webhook(templates.overprovision_dataset_template(name, datasetSizeInGb, round(current_dataset_usage, 2),recommendation))
                            logger.info(f'Redis {name} dataset is over provisioned, optimization required')

        # minimum throughput should be 100
        if throughput_cfg > 100:
            wait_until_subscription_gets_active()
            current_reqs = find_metric_value_for_down_scale(metrics, "requests-total").get("used_throughput")
            if current_reqs is not None:
                req_val = float(current_reqs)
                if req_val < (throughput_cfg * (config.THROUGHPUT_OVERPROVISION_THRESHOLD_PERCENT / 100.0)):
                    recommended_throughput = int(math.ceil(current_reqs / 100.0)) * 100
                    recommendation = (
                        f"Throughput usage is max {current_reqs:.2f} ops/sec out of {throughput_cfg} ops/sec configured. "
                        f"Consider resizing throughput to {recommended_throughput} ops/sec."
                    )
                    if config.ENABLE_DOWN_SCALING:
                        logger.info(f'Redis {name} throughput to be down scaled to {recommended_throughput}')
                        resp = safe_get(client.update_database, config.SUBSCRIPTION_ID, databaseId,
                                        payloads.scale_throughput_payload(name, recommended_throughput))
                        if resp is None:
                            continue

                        if resp.get("status") != "received":
                            send_webhook(templates.api_failure_template(
                                f"Redis throughput down scaling failed for {name} as status isn't received",
                                str(resp)))
                            logger.error(f"Redis {name} throughput down scaling failed")
                            continue

                        send_webhook(
                            templates.down_scale_throughput_success_template(name,req_val, throughput_cfg, recommended_throughput))
                        logger.info(f'Redis {name} throughput got down scaled successfully')
                    elif config.ENABLE_OVER_PROVISION_ALERTS:
                        send_webhook(templates.overprovision_throughput_template(name, throughput_cfg, req_val,recommendation))
                        logger.info(f'Redis {name} throughput is over provisioned, optimization required')


def record_scale_metadata(redis_name, db_id, dataset_size, throughput, scaled_value):
    r = redis.StrictRedis(host=config.REDIS_METADATA_HOST, port=config.REDIS_METADATA_PORT, decode_responses=True)
    now_ist = datetime.now(pytz.timezone(config.TIMEZONE)).strftime("%Y-%m-%d %H:%M:%S %Z")
    key = f"redis_upscaled_{redis_name}"
    r.hset(key, mapping={
        "date": now_ist,
        "database_id": db_id,
        "current_dataset": dataset_size,
        "current_throughput": throughput,
        "dataset_scaled_to": scaled_value
    })
    logger.info(f"Recorded scale metadata in Redis key: {key}")


def get_last_scaled_redis_metadata(redis_name):
    r = redis.StrictRedis(host=config.REDIS_METADATA_HOST, port=config.REDIS_METADATA_PORT, decode_responses=True)
    metadata_key = f"redis_upscaled_{redis_name}"

    if r.exists(metadata_key):
        last_scaled_date = r.hget(metadata_key, "date")
        last_scaled_from = r.hget(metadata_key, "current_dataset")
        last_scaled_to = r.hget(metadata_key, "dataset_scaled_to")
        extra_note = f"Last scaled on {last_scaled_date}, from {last_scaled_from}GB to {last_scaled_to}GB"
    else:
        extra_note = "No previous scale record found."
    return extra_note

def wait_until_subscription_gets_active():
    # check subscription is active, if not then poll until it gets active
    while True:
        sub = safe_get(client.get_subscription, config.SUBSCRIPTION_ID)
        if sub is None:
            break
        status = sub.get("status")
        if status == "active":
            break
        logger.info("Subscription not active yet. Waiting for subscription to get active....")
        time.sleep(config.CHECK_SUBSCRIPTION_INTERVAL_SECONDS)
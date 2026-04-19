def scale_dataset_payload(name, dataset_size_gb):
    body = {
        "dryRun": False,
        "name": name,
        "datasetSizeInGb": dataset_size_gb
    }
    return body

def scale_throughput_payload(name, throughput):
    body = {
        "dryRun": False,
        "name": name,
        "throughputMeasurement": {
            "by": "operations-per-second",
            "value": throughput
        }
    }
    return body




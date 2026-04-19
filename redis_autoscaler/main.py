from .scaler import perform_down_scale_operation, perform_up_scale_operation

def redis_autoscale():
    perform_up_scale_operation()
    perform_down_scale_operation()

if __name__ == "__main__":
    redis_autoscale()
from trafficlab.engine.queue_model import run_queue_model
from trafficlab.engine.simulation import run_micro

MODELS = {"micro": run_micro, "queue": run_queue_model}

import csv
from collections import deque

from locust.env import Environment
from locust import events


class BaseUserLoad:

    shape_type = None
    max_users = None
    ramp_duration = None
    hold_duration = None
    step_interval = None
    spike_size = None
    spike_duration = None
    baseline_users = None
    baseline_spawn_rate = None
    wave_count = None
    test_data = []
    shape_class = None
    locust_environment: Environment

    @classmethod
    def from_env(cls, environment: Environment):
        opts = environment.parsed_options
        cls.shape_type = opts.shape_type
        cls.max_users = opts.max_users
        cls.ramp_duration = opts.ramp_duration
        cls.hold_duration = opts.hold_duration
        cls.step_interval = opts.step_interval
        cls.spike_size = opts.spike_size
        cls.spike_duration = opts.spike_duration
        cls.baseline_users = opts.baseline_users
        cls.baseline_spawn_rate = opts.baseline_spawn_rate
        cls.wave_count = opts.wave_count
        cls.shape_type = opts.shape_type
        cls.locust_environment = environment


@events.init.add_listener
def _(environment: Environment, **kwargs):
    # TODO: implement Load Shaper
    pass


@events.init.add_listener
def _(environment: Environment, **kwargs):
    BaseUserLoad.from_env(environment=environment)


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    if hasattr(BaseUserLoad, "csv_path") and BaseUserLoad.csv_path:
        with open(BaseUserLoad.csv_path, newline="") as f:
            reader = csv.DictReader(f)
            all_rows = list(reader)

        worker_count = environment.runner.worker_count or 1
        worker_index = environment.runner.worker_index or 0

        chunk_size = len(all_rows) // worker_count
        start = worker_index * chunk_size
        end = start + chunk_size if worker_index != worker_count - 1 else len(all_rows)
        BaseUserLoad.test_data = deque(all_rows[start:end])

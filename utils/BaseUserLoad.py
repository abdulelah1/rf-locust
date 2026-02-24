import csv
import logging
from collections import deque

from locust.env import Environment
from locust import events


class BaseUserLoad:

    max_users = None
    spawning_rate = 1
    test_data = []
    locust_environment: Environment

    @classmethod
    def from_env(cls, environment: Environment):
        opts = environment.parsed_options
        logging.warning(opts)
        cls.max_users = opts.max_users
        cls.spawning_rate = opts.spawning_rate
        cls.locust_environment = environment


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

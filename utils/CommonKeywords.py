import csv
import logging
import os.path
import time
from collections import deque
from typing import Literal

import gevent
import locust.stats
from locust import HttpUser, events
from locust.runners import Runner, STATE_INIT, STATE_SPAWNING, STATE_RUNNING
from locust_plugins import set_up_iteration_limit
from robot.api.deco import keyword, not_keyword
from locust.env import Environment
from configargparse import Namespace
from datetime import datetime
from BaseUserLoad import BaseUserLoad
from locust.html import get_html_report
from locust.stats import get_stats_summary, update_stats_history
from robot.output.logger import write_to_console


class CommonKeywords:

    @keyword("Load Environment")
    def load_environment(self, max_users: int, csv_file_path: str,
                         iterations: int | None = None, grafana_url: str | None = None, pghost: str | None = None,
                         pgport: int = 5432, pgpassword: str | None = None, pguser: str | None = None,
                         test_name: str | None = None, pgdatabase: str = "postgres",
                         max_fail_ratio: float | None = None, min_req_sec: float | None = None):

        environment = Environment()
        parsed_options: Namespace = Namespace()
        parsed_options.__setattr__("headless", True)
        parsed_options.__setattr__("max_users", max_users)
        parsed_options.__setattr__("csv_file_path", csv_file_path)
        parsed_options.__setattr__("iterations", iterations)
        parsed_options.__setattr__("console_stats_interval", locust.stats.CONSOLE_STATS_INTERVAL_SEC)
        parsed_options.__setattr__("ips", 0)
        parsed_options.__setattr__("timescale", False)
        parsed_options.__setattr__("check_fail_ratio", max_fail_ratio)
        parsed_options.__setattr__("check_rps", min_req_sec)
        environment.parsed_options = parsed_options

        if grafana_url:
            parsed_options.__setattr__("grafana_url", grafana_url)
            parsed_options.__setattr__("pghost", pghost)
            parsed_options.__setattr__("pgport", pgport)
            parsed_options.__setattr__("pgpassword", pgpassword)
            parsed_options.__setattr__("pguser", pguser)
            parsed_options.__setattr__("pgdatabase", pgdatabase)
            parsed_options.__setattr__("worker", False)
            parsed_options.__setattr__("timescale", True)
            parsed_options.__setattr__("description", "")
            parsed_options.__setattr__("test_env", "")
            parsed_options.__setattr__("profile", "")
            parsed_options.__setattr__("test_version", "")
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            parsed_options.__setattr__("override_plan_name", f"{timestamp}" if test_name is None else f"{test_name}_{timestamp}")
            environment.parsed_options = parsed_options
        BaseUserLoad.locust_environment = environment

    @keyword("Run Load Test")
    def run_load_test(self, user: HttpUser):
        BaseUserLoad.locust_environment.user_classes = [user]
        env = BaseUserLoad.locust_environment
        env.locustfile = f"{user}"
        logging.warning(env.parsed_options)
        runner = env.create_local_runner()
        events.init.fire(environment=env)
        self.load_test_data()
        if env.parsed_options.iterations:
            set_up_iteration_limit(environment=env)
        self.worker(runner=runner)
        html_content = get_html_report(environment=runner.environment)
        output_dir = os.path.dirname(os.path.dirname(__file__))
        self.write_file(output_dir, file_name="locust.html", content=html_content)
        runner.stats.reset_all()

    @not_keyword
    def load_test_data(self):
        try:
            if hasattr(BaseUserLoad, "csv_path") and BaseUserLoad.csv_path:
                with open(BaseUserLoad.csv_path, newline="") as f:
                    reader = csv.DictReader(f)
                    all_rows = list(reader)

                worker_count = BaseUserLoad.locust_environment.runner.worker_count or 1
                worker_index = BaseUserLoad.locust_environment.runner.worker_index or 0

                chunk_size = list(all_rows) // worker_count
                start = worker_index * chunk_size
                end = start + chunk_size if worker_index != worker_count - 1 else len(all_rows)
                BaseUserLoad.test_data = deque(all_rows[start:end])
        except Exception as e:
            print(f"Err: Could not load test data csv file: {e}")

    @not_keyword
    def write_file(self, file_path: str, file_name: str, content: str) -> None:
        try:
            os.makedirs(file_path, exist_ok=True)
            full_path = os.path.join(file_path, file_name)
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            print(f"Err: cannot write locust html report: {e}")

    @not_keyword
    def worker(self, runner: Runner) -> None:
        write_to_console("Test about to start")
        runner.start(user_count=BaseUserLoad.max_users, spawn_rate=1)
        runner.environment.parsed_options.__setattr__("num_users", runner.user_count)
        runner.environment.events.test_start.fire(environment=BaseUserLoad.locust_environment)
        try:
            logging.warning(runner.state)
            while runner.state in (STATE_INIT, STATE_SPAWNING, STATE_RUNNING):
                summary = get_stats_summary(runner.stats)
                update_stats_history(runner)
                gevent.sleep(seconds=1)
                for line in summary:
                    write_to_console(f"\n{line}")

        finally:
            runner.environment.events.test_stop.fire(environment=runner.environment)
            logging.warning("Shape worker finished - test_stop event fired.")








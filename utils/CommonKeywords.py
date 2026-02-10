import csv
import os.path
import time
from collections import deque
from typing import Literal

import gevent
import locust.stats
from locust import HttpUser, events
from locust.runners import Runner, STATE_INIT, STATE_SPAWNING, STATE_RUNNING
from robot.api.deco import keyword, not_keyword
from locust.env import Environment
from configargparse import Namespace
from datetime import datetime
from utils.BaseUserLoad import BaseUserLoad
from locust.html import get_html_report
from locust.stats import get_stats_summary, update_stats_history



class CommonKeywords:

    @keyword("Load Environment")
    def load_environment(self, max_users: int, time_limit: str, csv_file_path: str,
                         shape_type: str = Literal["constant", "ramp", "endurance", "step", "spike", "wave"],
                         ramp_duration: int = 10, hold_duration: int = 3, step_interval: int = 30,
                         spike_size: int = 0, spike_duration: int = 0, baseline_users_after_before_spikes: int = 10,
                         baseline_ramp_up_duration_after_before_spikes: int = 2, wave_count: int = 1,
                         iterations: int | None = None, grafana_url: str | None = None, pghost: str | None = None,
                         pgport: int = 5432, pgpassword: str | None = None, pguser: str | None = None,
                         test_name: str | None = None, pgdatabase: str = "postgres"):

        environment = Environment()
        parsed_options: Namespace = Namespace()
        parsed_options.__setattr__("max_users", max_users)
        parsed_options.__setattr__("time_limit", time_limit)
        parsed_options.__setattr__("csv_file_path", csv_file_path)
        parsed_options.__setattr__("shape_type", shape_type)
        parsed_options.__setattr__("ramp_duration", ramp_duration)
        parsed_options.__setattr__("hold_duration", hold_duration)
        parsed_options.__setattr__("step_interval", step_interval)
        parsed_options.__setattr__("spike_size", spike_size)
        parsed_options.__setattr__("spike_duration", spike_duration)
        parsed_options.__setattr__("baseline_users_after_before_spikes",
                                   baseline_users_after_before_spikes)
        parsed_options.__setattr__("baseline_ramp_up_duration_after_before_spikes",
                                   baseline_ramp_up_duration_after_before_spikes)
        parsed_options.__setattr__("wave_count", wave_count)
        parsed_options.__setattr__("iterations", iterations)
        parsed_options.__setattr__("console_stats_interval", locust.stats.CONSOLE_STATS_INTERVAL_SEC)
        parsed_options.__setattr__("ips", 0)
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

    @keyword("Run Load Test")
    def run_load_test(self, user: HttpUser):
        BaseUserLoad.locust_environment.user_classes = [user]
        env = BaseUserLoad.locust_environment
        env.parsed_options.__setattr__("locustfile", f"{user}")
        runner = env.create_local_runner()
        events.init.fire(environment=env)
        self.load_test_data()
        if env.parsed_options.iterations:
            set_up_iteration_limit(environment=env)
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
    def shape_worker(self, runner: Runner) -> None:
        print("Shape worker starting")
        runner.environment.parsed_options.__setattr__("num_users", runner.user_count)
        runner.environment.events.test_start.fire(environment=BaseUserLoad.locust_environment)
        try:
            while runner.state in (STATE_INIT, STATE_SPAWNING, STATE_RUNNING):
                shape_adjusted_start = time.time()
                current_tick = (
                    runner.environment.shape_class.tick()
                    if runner.environment.shape_class is not None
                    else None
                )

                if current_tick is None:
                    print("Shape test stopping")
                    if runner.environment.parsed_options and runner.environment.parsed_options.headless:
                        runner.environment.events.quitting.fire(environment=runner.environment)
                        runner.quit()
                    else:
                        runner.environment.events.test_stopping.fire(environment=runner.environment)
                        runner.stop()

                    runner.shape_greenlet = None
                    runner.shape_last_tick = None
                    break
                elif runner.shape_last_tick != current_tick:
                    if len(current_tick) == 2:
                        user_count, spawn_rate = current_tick
                        user_classes = None
                    else:
                        user_count, spawn_rate, user_classes = current_tick

                    runner.environment.parsed_options.num_users = user_count
                    print(
                        "Shape test updating to %d users at %.2f spawn rate" % (user_count, spawn_rate)
                    )
                    runner.start(user_count=user_count, spawn_rate=spawn_rate, user_classes=user_classes)
                    runner.environment.events.spawning_complete.fire(user_count=user_count)
                    runner.shape_last_tick = current_tick

                shape_adjustment_time_ms = time.time() - shape_adjusted_start
                gevent.sleep(max(1 - shape_adjustment_time_ms, 0))

                summary = get_stats_summary(runner.stats)
                update_stats_history(runner)
                for line in summary:
                    print(f"\n{line}")

        finally:
            runner.environment.events.test_stop.fire(environment=runner.environment)
            print("Shape worker finished - test_stop event fired.")








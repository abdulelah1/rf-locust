import importlib
import json
import os
import re
from typing import List, Literal, Any

from locust import HttpUser
from uuid import uuid4


class TaskObject:
    def __int__(self, name: str, method: str, query_params: dict, body: dict, has_correlation: bool,
                weight: int = 0, uri: str = None):
        self.name = name
        self.method = method
        self.query_params = query_params
        self.body = body
        self.has_correlation = has_correlation
        self.weight = weight
        self.uri = uri


class LocustFileGenerator:
    tasks: List[TaskObject] = []
    is_sequential = False
    is_initialized = False
    scenario_name: str = None
    stop_on_fail = False
    correlations = {}

    def generator_init(self, scenario_name: str, is_sequential: bool, stop_on_fail: bool):
        self.scenario_name = scenario_name
        self.is_sequential = is_sequential
        self.stop_on_fail = stop_on_fail
        self.is_initialized = True

    # TODO: Implement Locust Task Addition Logic
    def add_task(self, name: str, query_params: dict = None, body: dict = None, method: str = Literal[""], weight=0, uri: str = None):
        if not self.is_initialized:
            raise Exception("You need to initialize the generator before adding a task by calling the keyword 'Init "
                            "Generator'")

        has_correlation = self.correlation_detector(body=body) if body else False
        task = TaskObject()
        task.name = name
        task.method = method
        task.query_params = query_params
        task.body = body
        task.has_correlation = has_correlation
        task.weight = weight
        task.uri = uri

        self.tasks.append(task)

    def _scenario_to_class_name(self, scenario_name: str) -> str:
        # Must match the class naming you used in generate_content()
        s = (scenario_name or "scenario").strip().lower()
        s = re.sub(r"[^a-z0-9]+", "_", s).strip("_") or "scenario"
        return "".join(part.capitalize() for part in s.split("_")) + "User"

    def generate(self):
        """
        Robot keyword-friendly:
        - Writes file to ./locust_files/
        - Imports it dynamically
        - Returns the generated HttpUser subclass (so next keyword can run it)
        """
        if not self.is_initialized:
            raise Exception("Generator not initialized. Call generator_init(...) first.")

        content = self.generate_content()

        output_dir = "locust_files"
        os.makedirs(output_dir, exist_ok=True)

        scenario = (self.scenario_name or "scenario").strip().lower()
        scenario = re.sub(r"[^a-z0-9]+", "_", scenario).strip("_") or "scenario"
        file_path = os.path.join(output_dir, f"locustfile_{scenario}.py")

        with open(file_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)

        abs_path = os.path.abspath(file_path)

        # Dynamic import from file path (works even if locust_files isn't a package)
        module_name = f"generated_locust_{scenario}_{uuid4().hex}"
        spec = importlib.util.spec_from_file_location(module_name, abs_path)
        if spec is None or spec.loader is None:
            raise Exception(f"Failed to create import spec for: {abs_path}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        class_name = self._scenario_to_class_name(self.scenario_name)
        user_cls = getattr(module, class_name, None)
        if user_cls is None:
            raise Exception(f"Generated module missing expected class: {class_name}")

        if not isinstance(user_cls, type) or not issubclass(user_cls, HttpUser):
            raise Exception(f"{class_name} exists but is not a Locust HttpUser subclass")

        # Return the class so Robot can pass it to the next keyword
        return user_cls

    def generate_content(self) -> str:
        """
        Generates a complete locustfile.py content as a single string.
        - If sequential: one task that runs all requests in order.
        - If not: one task per request (weighted).
        - If any correlation exists: include correlation helpers and apply them on request bodies.
        """
        if not self.is_initialized:
            raise Exception("Generator not initialized. Call generator_init(...) first.")
        if not self.tasks:
            raise Exception("No tasks added. Call add_task(...) first.")

        def to_identifier(name: str) -> str:
            s = name.strip().lower()
            s = re.sub(r"[^a-z0-9]+", "_", s)
            s = re.sub(r"_+", "_", s).strip("_")
            if not s:
                s = "task"
            if s[0].isdigit():
                s = f"task_{s}"
            return s

        def py_str(obj: Any) -> str:
            # Pretty safe for dict/list primitives
            return json.dumps(obj, ensure_ascii=False)

        scenario_class = to_identifier(self.scenario_name or "scenario")
        scenario_class = "".join(part.capitalize() for part in scenario_class.split("_")) + "User"

        any_correlation = any(getattr(t, "has_correlation", False) for t in self.tasks)
        stop_on_fail = bool(self.stop_on_fail)
        is_seq = bool(self.is_sequential)

        # Pre-render a correlations dict for the generated file
        correlations_literal = py_str(self.correlations or {})

        lines = []
        lines.append("from __future__ import annotations")
        lines.append("")
        lines.append("import copy")
        lines.append("import json")
        lines.append("from typing import Any, Dict, Optional")
        lines.append("")
        lines.append("from locust import HttpUser, task, between")
        if is_seq:
            lines.append("from locust import SequentialTaskSet")
        if stop_on_fail:
            lines.append("from locust.exception import StopUser")
        lines.append("")
        lines.append("")
        lines.append(f"class {scenario_class}({ 'HttpUser' }):")
        lines.append("    wait_time = between(1, 2)")
        lines.append("    host = 'https://google.com'")
        lines.append(f"    stop_on_fail: bool = {str(stop_on_fail)}")
        lines.append(f"    correlations: Dict[str, Dict[str, Any]] = {correlations_literal}")
        lines.append("")

        # ---- Correlation helpers (only if needed) ----
        if any_correlation:
            lines.append("    def correlation_handler(self, task_name: str, json_response: Dict[str, Any]) -> None:")
            lines.append("        \"\"\"")
            lines.append("        Extracts correlated fields from json_response into self.correlations[task_name][field_path].")
            lines.append("        Supports dotted paths and lists (takes first element when encountering a list).")
            lines.append("        \"\"\"")
            lines.append("        correlation_fields = self.correlations.get(task_name, {})")
            lines.append("        if not correlation_fields:")
            lines.append("            return")
            lines.append("")
            lines.append("        for field_path in list(correlation_fields.keys()):")
            lines.append("            current: Any = json_response")
            lines.append("            for part in field_path.split('.'):")
            lines.append("                if isinstance(current, list):")
            lines.append("                    current = current[0] if current else {}")
            lines.append("                if not isinstance(current, dict):")
            lines.append("                    current = {}")
            lines.append("                    break")
            lines.append("                current = current.get(part, {})")
            lines.append("")
            lines.append("            if current != {}:")
            lines.append("                self.correlations[task_name][field_path] = current")
            lines.append("")
            lines.append("")
            lines.append("    def resolve_correlations(self, payload: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:")
            lines.append("        \"\"\"")
            lines.append("        Replaces any string values like 'Task Name^field.path' with the stored correlation value.")
            lines.append("        - Task name is normalized to snake_case lower (same as generator's correlation_detector).")
            lines.append("        \"\"\"")
            lines.append("        if payload is None:")
            lines.append("            return None")
            lines.append("        data = copy.deepcopy(payload)")
            lines.append("")
            lines.append("        def norm_task_name(raw: str) -> str:")
            lines.append("            raw = raw.strip().lower()")
            lines.append("            raw = ''.join(ch if ch.isalnum() else '_' for ch in raw)")
            lines.append("            while '__' in raw:")
            lines.append("                raw = raw.replace('__', '_')")
            lines.append("            return raw.strip('_')")
            lines.append("")
            lines.append("        for k, v in list(data.items()):")
            lines.append("            if isinstance(v, str) and '^' in v:")
            lines.append("                tname, field = v.split('^', 1)")
            lines.append("                tname = norm_task_name(tname)")
            lines.append("                stored = self.correlations.get(tname, {}).get(field)")
            lines.append("                if stored is not None:")
            lines.append("                    data[k] = stored")
            lines.append("        return data")
            lines.append("")
            lines.append("")

        # ---- Request helper ----
        lines.append("    def _request(self, name: str, method: str, uri: str, params: Optional[Dict[str, Any]] = None, json_body: Optional[Dict[str, Any]] = None) -> None:")
        lines.append("        method = (method or 'GET').upper()")
        if any_correlation:
            lines.append("        json_body = self.resolve_correlations(json_body)")
        lines.append("        kwargs: Dict[str, Any] = {}")
        lines.append("        if params:")
        lines.append("            kwargs['params'] = params")
        lines.append("        if json_body is not None:")
        lines.append("            kwargs['json'] = json_body")
        lines.append("")
        lines.append("        with self.client.request(method, uri, name=name, catch_response=True, **kwargs) as resp:")
        lines.append("            ok = 200 <= resp.status_code < 300")
        lines.append("            if not ok:")
        lines.append("                resp.failure(f\"HTTP {resp.status_code}: {resp.text[:300]}\")")
        if stop_on_fail:
            lines.append("                if self.stop_on_fail:")
            lines.append("                    raise StopUser()")
        lines.append("                return")
        lines.append("")
        if any_correlation:
            lines.append("            try:")
            lines.append("                data = resp.json()")
            lines.append("            except Exception:")
            lines.append("                data = None")
            lines.append("            if isinstance(data, dict):")
            lines.append("                task_key = name.strip().lower().replace(' ', '_')")
            lines.append("                self.correlation_handler(task_key, data)")

        # ---- Tasks generation ----
        if is_seq:
            lines.append("    @task")
            lines.append("    def scenario(self) -> None:")
            for t in self.tasks:
                t_name = getattr(t, "name", "Task")
                t_method = getattr(t, "method", "GET") or "GET"
                t_uri = getattr(t, "uri", "/")
                t_params = getattr(t, "query_params", None)
                t_body = getattr(t, "body", None)

                lines.append(
                    f"        self._request("
                    f"name={py_str(t_name)}, "
                    f"method={py_str(t_method)}, "
                    f"uri={py_str(t_uri)}, "
                    f"params={py_str(t_params) if t_params is not None else 'None'}, "
                    f"json_body={py_str(t_body) if t_body is not None else 'None'}"
                    f")"
                )
        else:
            for t in self.tasks:
                t_name = getattr(t, "name", "Task")
                t_method = getattr(t, "method", "GET") or "GET"
                t_uri = getattr(t, "uri", "/")
                t_params = getattr(t, "query_params", None)
                t_body = getattr(t, "body", None)
                t_weight = int(getattr(t, "weight", 1) or 1)
                fn_name = to_identifier(t_name)

                lines.append(f"    @task({t_weight})")
                lines.append(f"    def {fn_name}(self) -> None:")
                lines.append(
                    f"        self._request("
                    f"name={py_str(t_name)}, "
                    f"method={py_str(t_method)}, "
                    f"uri={py_str(t_uri)}, "
                    f"params={py_str(t_params) if t_params is not None else 'None'}, "
                    f"json_body={py_str(t_body) if t_body is not None else 'None'}"
                    f")"
                )
                lines.append("")

        lines.append("")
        return "\n".join(lines)

    def correlation_detector(self, body: dict) -> bool:
        result = False
        for key, val in body.items():
            has_correlation = val.__contains__("^")
            if has_correlation:
                result = True
                split_value = val.split("^")
                task_name = split_value[0].lower().replace(" ", "_")
                key_name = split_value[1]
                if self.correlations.get(task_name, None) is None:
                    self.correlations[task_name] = {}
                self.correlations[task_name][key_name] = None

        return result

    # TODO:  this will be in the generated locust file
    def correlation_handler(self, task_name: str, json_response: dict):
        correlation_fields = self.correlations.get(task_name, {})

        for key in correlation_fields.keys():
            split_key = key.split('.')
            current = json_response
            for part in split_key:
                if isinstance(current, list):
                    current = current[0]
                current = current.get(part, {})

            if current != {}:
                self.correlations[task_name][key] = current
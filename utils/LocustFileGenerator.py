from typing import List
from robot.api.deco import keyword


class TaskObject:
    def __int__(self, name: str, method: str, query_params: dict, body: dict, has_correlation: bool,
                weight: int = 0, uri: str = None):
        pass


class LocustFileGenerator:
    tasks: List[TaskObject] = []
    is_sequential = False
    is_initialized = False
    scenario_name: str = None
    stop_on_fail = False
    correlations = {}

    # TODO: Implement Generator Initialization
    def generator_init(self):
        pass

    # TODO: Implement Locust Task Addition Logic
    def add_task(self):
        pass

    # TODO: implement locust file writing logic
    def generate(self):
        pass

    # TODO: implement locust file content generation logic
    def generate_content(self):
        pass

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
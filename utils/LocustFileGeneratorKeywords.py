from typing import Literal
from robot.api.deco import keyword
from LocustFileGenerator import LocustFileGenerator

generator = LocustFileGenerator()


@keyword("Init Generator")
def generator_init(scenario_name: str, is_sequential: bool = False, stop_on_fail: bool = False):
    return generator.generator_init(scenario_name=scenario_name, is_sequential=is_sequential, stop_on_fail=stop_on_fail)


@keyword("Add Task")
def add_task(name: str, query_params: dict = None, body: dict = None, method: str = Literal[""], weight=0, uri: str = None):
    return generator.add_task(name=name, query_params=query_params, body=body, method=method, weight=weight, uri=uri)


@keyword("Generate Test File")
def generate():
    return generator.generate()

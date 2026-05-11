"""Scenario registry. Maps scenario numbers to concrete Scenario subclasses."""

from typing import Type

from ..config import scenario_dir
from .base import Scenario
from .scenario_1 import Scenario1
from .scenario_2 import Scenario2
from .scenario_3 import Scenario3

_REGISTRY: dict[int, Type[Scenario]] = {
    1: Scenario1,
    2: Scenario2,
    3: Scenario3,
}


def load_scenario(num: int) -> Scenario:
    """Instantiate the Scenario subclass for the given number, loading its data files."""
    try:
        cls = _REGISTRY[num]
    except KeyError as e:
        raise ValueError(f"Unknown scenario {num}. Available: {sorted(_REGISTRY)}.") from e
    return cls(scenario_dir(num))

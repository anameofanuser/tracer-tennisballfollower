from abc import ABC, abstractmethod

from .common import AngularPidState, ControlOutput, reset_angular_state
from .params import ControlParams


class BaseIbvsController(ABC):
    name: str = "base"

    def __init__(self, params: ControlParams):
        self.params = params
        self.angular_state = AngularPidState()

    def reset(self, full: bool = False) -> None:
        reset_angular_state(self.angular_state)
        self.on_reset(full)

    def on_reset(self, full: bool) -> None:
        pass

    @abstractmethod
    def compute_track(
        self,
        filtered_error: float,
        area_ratio: float,
        dt: float,
    ) -> ControlOutput:
        raise NotImplementedError

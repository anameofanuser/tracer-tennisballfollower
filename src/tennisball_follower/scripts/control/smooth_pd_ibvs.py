"""v2.1 — PD 转向 + 边转边走（线性混合）+ cmd_vel 斜坡限幅."""

from .base import BaseIbvsController
from .common import (
    ControlOutput,
    SlewState,
    apply_slew,
    compute_angular_pid,
    compute_linear_blended,
    pid_tag,
)


class SmoothPdIbvsController(BaseIbvsController):
    name = "smooth_pd_ibvs"

    def __init__(self, params):
        super().__init__(params)
        self.slew = SlewState()

    def on_reset(self, full: bool) -> None:
        self.slew = SlewState()

    def compute_track(self, filtered_error: float, area_ratio: float, dt: float) -> ControlOutput:
        angular_z, p_term, i_term, d_term = compute_angular_pid(
            self.params, self.angular_state, filtered_error, dt
        )
        linear_raw, align = compute_linear_blended(self.params, filtered_error, area_ratio)
        linear_x, angular_z = apply_slew(
            self.params,
            self.slew,
            linear_raw,
            angular_z,
        )
        return ControlOutput(
            linear_x=linear_x,
            angular_z=angular_z,
            p_term=p_term,
            i_term=i_term,
            d_term=d_term,
            linear_raw=linear_raw,
            align_scale=align,
            tag=f"Smooth-{pid_tag(self.params)}",
        )

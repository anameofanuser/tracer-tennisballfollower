"""v2.0 — 横向 PD + 对准后才前进."""

from .base import BaseIbvsController
from .common import ControlOutput, compute_angular_pid, compute_linear_gated, pid_tag


class PdIbvsController(BaseIbvsController):
    name = "pd_ibvs"

    def compute_track(self, filtered_error: float, area_ratio: float, dt: float) -> ControlOutput:
        angular_z, p_term, i_term, d_term = compute_angular_pid(
            self.params, self.angular_state, filtered_error, dt
        )
        linear_x = compute_linear_gated(self.params, filtered_error, area_ratio)
        return ControlOutput(
            linear_x=linear_x,
            angular_z=angular_z,
            p_term=p_term,
            i_term=i_term,
            d_term=d_term,
            linear_raw=linear_x,
            align_scale=1.0 if linear_x > 0.0 else 0.0,
            tag=pid_tag(self.params),
        )

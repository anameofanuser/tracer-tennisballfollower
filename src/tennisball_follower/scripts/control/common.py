from dataclasses import dataclass, field

from .params import ControlParams


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass
class AngularPidState:
    prev_filtered_error: float | None = None
    error_integral: float = 0.0


@dataclass
class SlewState:
    linear_x: float = 0.0
    angular_z: float = 0.0


@dataclass
class ControlOutput:
    linear_x: float
    angular_z: float
    p_term: float = 0.0
    i_term: float = 0.0
    d_term: float = 0.0
    linear_raw: float = 0.0
    align_scale: float = 1.0
    tag: str = "P"


def reset_angular_state(state: AngularPidState, clear_error: bool = False) -> None:
    state.prev_filtered_error = None
    state.error_integral = 0.0


def compute_angular_pid(
    params: ControlParams,
    state: AngularPidState,
    filtered_error: float,
    dt: float,
) -> tuple[float, float, float, float]:
    if abs(filtered_error) < params.angular_deadband:
        reset_angular_state(state)
        return 0.0, 0.0, 0.0, 0.0

    if state.prev_filtered_error is None or dt <= 1e-4:
        d_error = 0.0
    else:
        d_error = (filtered_error - state.prev_filtered_error) / dt

    if params.ki_ang > 0.0:
        state.error_integral += filtered_error * dt
        state.error_integral = clamp(
            state.error_integral,
            -params.integral_max_ang,
            params.integral_max_ang,
        )
    else:
        state.error_integral = 0.0

    p_term = -params.kp_ang * filtered_error
    i_term = -params.ki_ang * state.error_integral
    d_term = -params.kd_ang * d_error
    angular_z = clamp(
        p_term + i_term + d_term,
        -params.max_angular,
        params.max_angular,
    )
    state.prev_filtered_error = filtered_error
    return angular_z, p_term, i_term, d_term


def compute_linear_gated(params: ControlParams, filtered_error: float, area_ratio: float) -> float:
    if abs(filtered_error) >= params.center_tolerance:
        return 0.0
    linear_x = params.kp_lin * (params.target_area_ratio - area_ratio)
    return clamp(linear_x, 0.0, params.max_linear)


def compute_linear_blended(params: ControlParams, filtered_error: float, area_ratio: float) -> tuple[float, float]:
    err_full = max(params.linear_blend_err_full, 1e-3)
    align = clamp(1.0 - abs(filtered_error) / err_full, 0.0, 1.0)
    distance = max(params.target_area_ratio - area_ratio, 0.0)
    linear_raw = params.kp_lin * distance * align
    return clamp(linear_raw, 0.0, params.max_linear), align


def apply_slew(
    params: ControlParams,
    slew: SlewState,
    target_linear: float,
    target_angular: float,
) -> tuple[float, float]:
    linear_x = target_linear
    angular_z = target_angular
    if params.max_linear_delta > 0.0:
        linear_x = clamp(
            target_linear,
            slew.linear_x - params.max_linear_delta,
            slew.linear_x + params.max_linear_delta,
        )
    if params.max_angular_delta > 0.0:
        angular_z = clamp(
            target_angular,
            slew.angular_z - params.max_angular_delta,
            slew.angular_z + params.max_angular_delta,
        )
    slew.linear_x = linear_x
    slew.angular_z = angular_z
    return linear_x, angular_z


def pid_tag(params: ControlParams) -> str:
    if params.kd_ang > 0.0:
        return "PD"
    if params.ki_ang > 0.0:
        return "PID"
    return "P"

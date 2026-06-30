from dataclasses import dataclass


@dataclass
class ControlParams:
    kp_ang: float = 0.9
    ki_ang: float = 0.0
    kd_ang: float = 0.0
    integral_max_ang: float = 0.30
    kp_lin: float = 0.25
    max_linear: float = 0.18
    max_angular: float = 0.45
    center_tolerance: float = 0.10
    angular_deadband: float = 0.0
    target_area_ratio: float = 0.06
    error_filter_alpha: float = 0.30
    linear_blend_err_full: float = 0.40
    max_linear_delta: float = 0.05
    max_angular_delta: float = 0.10

    @classmethod
    def from_node(cls, node) -> "ControlParams":
        return cls(
            kp_ang=float(node.get_parameter("kp_ang").value),
            ki_ang=float(node.get_parameter("ki_ang").value),
            kd_ang=float(node.get_parameter("kd_ang").value),
            integral_max_ang=float(node.get_parameter("integral_max_ang").value),
            kp_lin=float(node.get_parameter("kp_lin").value),
            max_linear=float(node.get_parameter("max_linear").value),
            max_angular=float(node.get_parameter("max_angular").value),
            center_tolerance=float(node.get_parameter("center_tolerance").value),
            angular_deadband=float(node.get_parameter("angular_deadband").value),
            target_area_ratio=float(node.get_parameter("target_area_ratio").value),
            error_filter_alpha=float(node.get_parameter("error_filter_alpha").value),
            linear_blend_err_full=float(node.get_parameter("linear_blend_err_full").value),
            max_linear_delta=float(node.get_parameter("max_linear_delta").value),
            max_angular_delta=float(node.get_parameter("max_angular_delta").value),
        )

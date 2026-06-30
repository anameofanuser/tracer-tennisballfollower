"""v1.1 — P + 转向死区（angular_deadband > 0 时小误差不转）."""

from .p_ibvs import PIbvsController


class PDeadbandIbvsController(PIbvsController):
    name = "p_deadband_ibvs"

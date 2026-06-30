from .p_deadband_ibvs import PDeadbandIbvsController
from .p_ibvs import PIbvsController
from .params import ControlParams
from .pd_ibvs import PdIbvsController
from .smooth_pd_ibvs import SmoothPdIbvsController

CONTROLLERS = {
    "p_ibvs": PIbvsController,
    "p_deadband_ibvs": PDeadbandIbvsController,
    "pd_ibvs": PdIbvsController,
    "smooth_pd_ibvs": SmoothPdIbvsController,
}


def create_controller(control_type: str, params: ControlParams):
    key = (control_type or "p_ibvs").strip().lower()
    cls = CONTROLLERS.get(key)
    if cls is None:
        raise ValueError(
            f"Unknown control_type '{control_type}'. "
            f"Available: {', '.join(sorted(CONTROLLERS))}"
        )
    return cls(params)

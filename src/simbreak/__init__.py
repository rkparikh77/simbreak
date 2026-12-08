"""simbreak: where, and how fast, a physics simulator stops agreeing with physics."""
from .case import Case, Setting, fit_order, measured_orders, run_case, run_setting
from .cases import CASES

__version__ = "0.1.0"
__all__ = ["CASES", "Case", "Setting", "run_case", "run_setting", "fit_order", "measured_orders"]

"""Decision geometry for calibrated, stationary Pauli channels."""

from .model import channel, envelope
from .evidence import assess, replay

from .projected import projected
from .sensitivity import sensitivity

__all__ = ["channel", "envelope", "assess", "replay", "projected", "sensitivity"]
__version__ = "0.3.0"

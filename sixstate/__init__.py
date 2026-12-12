"""Decision geometry for calibrated, stationary Pauli channels."""

from .model import channel, envelope
from .evidence import assess, replay

from .projected import projected

__all__ = ["channel", "envelope", "assess", "replay", "projected"]
__version__ = "0.2.0"

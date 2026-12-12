"""Decision geometry for calibrated, stationary Pauli channels."""

from .model import channel, envelope
from .evidence import assess, replay

__all__ = ["channel", "envelope", "assess", "replay"]
__version__ = "0.1.0"

"""Decision geometry for calibrated, stationary Pauli channels."""

from .model import channel, envelope
from .evidence import assess, replay

from .projected import projected
from .coincidences import coincidences
from .sensitivity import sensitivity

__all__ = ["channel", "envelope", "assess", "replay", "projected", "sensitivity", "coincidences"]
__version__ = "0.4.0"

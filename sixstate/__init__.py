"""Decision geometry for calibrated, stationary Pauli channels."""

from .model import channel, envelope
from .evidence import assess, replay

from .projected import projected
from .coincidences import coincidences
from .crossbasis import crosscheck
from .sensitivity import sensitivity
from .verification import verify_crosscheck

__all__ = ["channel", "envelope", "assess", "replay", "projected", "sensitivity", "coincidences", "crosscheck",
           "verify_crosscheck"]
__version__ = "0.6.0"

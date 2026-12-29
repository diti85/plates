"""Animated SVG cards for a README, with the text drawn as outlines."""

__version__ = "0.1.0"

from .config import build, load, snippet, stale, write  # noqa: E402
from .doc import Doc, n, num  # noqa: E402
from .layouts import KINDS, PlateError  # noqa: E402
from .themes import THEMES, Theme  # noqa: E402
from .visuals import REGISTRY, visual  # noqa: E402

__all__ = [
    "build", "load", "snippet", "stale", "write", "Doc", "n", "num", "KINDS", "PlateError",
    "THEMES", "Theme", "REGISTRY", "visual", "__version__",
]

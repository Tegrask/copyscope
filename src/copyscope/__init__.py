from importlib.metadata import version

from .storage import overlap as overlap
from .trace import Report as Report
from .trace import trace as trace

__version__ = version("copyscope")

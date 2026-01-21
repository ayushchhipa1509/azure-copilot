"""
Guardrails Module
Security and policy enforcement for multi-cloud resource management agent
"""

__version__ = "1.0.0"

from .base import BaseGuardrail, GuardrailResult
from .config import load_config, get_config

__all__ = [
    "BaseGuardrail",
    "GuardrailResult",
    "load_config",
    "get_config",
]

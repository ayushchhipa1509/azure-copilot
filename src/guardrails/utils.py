"""
Guardrail Utilities
Helper functions for guardrail configuration
"""
from typing import Dict, Any
from .config import get_config


def get_guardrail_config_from_selection(mode: str) -> Dict[str, Any]:
    """
    Generate guardrail config from sidebar selection
    
    Args:
        mode: Guardrail mode selection ("All Guardrails", "NeMo Only", etc.)
    
    Returns:
        Dictionary with guardrail configuration (guardrails section)
    """
    # get_config() already returns the guardrails section
    base_config = get_config()
    
    if mode == "None (Disabled)":
        return {
            "enabled": False,
            "nemo": {"enabled": False},
            "guardrails_ai": {"enabled": False},
            "custom_cloud": {"enabled": False},
            "hybrid": {"enabled": False}
        }
    elif mode == "NeMo Only":
        return {
            "enabled": True,
            "nemo": base_config.get("nemo", {}).copy(),
            "guardrails_ai": {"enabled": False},
            "custom_cloud": {"enabled": False},
            "hybrid": {"enabled": False}
        }
    elif mode == "Guardrails AI Only":
        return {
            "enabled": True,
            "nemo": {"enabled": False},
            "guardrails_ai": base_config.get("guardrails_ai", {}).copy(),
            "custom_cloud": {"enabled": False},
            "hybrid": {"enabled": False}
        }
    elif mode == "Custom Cloud Only":
        return {
            "enabled": True,
            "nemo": {"enabled": False},
            "guardrails_ai": {"enabled": False},
            "custom_cloud": base_config.get("custom_cloud", {}).copy(),
            "hybrid": {"enabled": False}
        }
    elif mode == "Hybrid Orchestrator":
        return {
            "enabled": True,
            "nemo": base_config.get("nemo", {}).copy(),
            "guardrails_ai": base_config.get("guardrails_ai", {}).copy(),
            "custom_cloud": base_config.get("custom_cloud", {}).copy(),
            "hybrid": {
                "enabled": True,
                "enabled_guardrails": ["nemo", "guardrails_ai", "custom"],
                "execution_mode": "sequential",
                "fail_fast": True
            }
        }
    else:  # "All Guardrails" - default
        return base_config


def get_active_guardrails_list(mode: str) -> list:
    """Get list of active guardrail names for display"""
    if mode == "None (Disabled)":
        return []
    elif mode == "NeMo Only":
        return ["NeMo Guardrails"]
    elif mode == "Guardrails AI Only":
        return ["Guardrails AI"]
    elif mode == "Custom Cloud Only":
        return ["Custom Cloud Guardrail"]
    elif mode == "Hybrid Orchestrator":
        return ["Hybrid Orchestrator (All)"]
    else:  # "All Guardrails"
        return ["NeMo Guardrails", "Guardrails AI", "Custom Cloud Guardrail"]

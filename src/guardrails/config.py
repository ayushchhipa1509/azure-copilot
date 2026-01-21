"""
Guardrail Configuration Management
Loads and manages guardrail configuration from YAML file
"""
import os
import yaml
from typing import Dict, Any
from pathlib import Path


def get_config_path() -> Path:
    """Get the path to guardrails config file"""
    # Try multiple locations
    possible_paths = [
        Path("config/guardrails_config.yaml"),
        Path("guardrails_config.yaml"),
        Path(os.getenv("GUARDRAILS_CONFIG_PATH", "")),
    ]
    
    for path in possible_paths:
        if path and path.exists():
            return path
    
    # Return default path (will create if needed)
    return Path("config/guardrails_config.yaml")


def load_config(config_path: str = None) -> Dict[str, Any]:
    """
    Load guardrail configuration from YAML file
    
    Args:
        config_path: Optional path to config file
    
    Returns:
        Dictionary with guardrail configuration
    """
    if config_path:
        path = Path(config_path)
    else:
        path = get_config_path()
    
    # Create default config if file doesn't exist
    if not path.exists():
        default_config = get_default_config()
        # Create directory if needed
        path.parent.mkdir(parents=True, exist_ok=True)
        # Save default config
        with open(path, 'w') as f:
            yaml.dump(default_config, f, default_flow_style=False)
        return default_config
    
    # Load existing config
    with open(path, 'r') as f:
        config = yaml.safe_load(f) or {}
    
    # Merge with defaults to ensure all keys exist
    default_config = get_default_config()
    return _merge_config(default_config, config)


def get_default_config() -> Dict[str, Any]:
    """Get default guardrail configuration"""
    return {
        "guardrails": {
            "enabled": True,
            "mode": "strict",  # strict, moderate, permissive
            
            "nemo": {
                "enabled": True,
                "config_path": "./config/nemo",
                "check_input": True,
                "check_output": True
            },
            
            "guardrails_ai": {
                "enabled": True,
                "pii_entities": ["EMAIL", "PHONE"],  # Removed SSN, CREDIT_CARD (not needed for cloud management chat)
                "max_cost": 1000,
                "check_parameters": True,
                "check_output": True
            },
            
            "custom_cloud": {
                "enabled": True,
                "protected_environments": ["prod", "production"],
                "dangerous_operations": ["delete", "terminate", "destroy"],
                "max_cost": 1000,
                "allowed_regions": [],  # Empty = all allowed
                "sandbox": {
                    "timeout_seconds": 60,
                    "max_memory_mb": 512,
                    "max_cpu_seconds": 30,
                    "allowed_imports": [
                        "src.services.azure.resources",
                        "json",
                        "datetime"
                    ],
                    "blocked_imports": [
                        "os",
                        "subprocess",
                        "sys",
                        "socket",
                        "urllib",
                        "requests",
                        "pickle",
                        "marshal"
                    ]
                }
            },
            
            "hybrid": {
                "enabled": False,
                "enabled_guardrails": ["nemo", "guardrails_ai", "custom"],
                "execution_mode": "sequential",  # or "parallel"
                "fail_fast": True
            }
        }
    }


def _merge_config(default: Dict, user: Dict) -> Dict:
    """Recursively merge user config with defaults"""
    result = default.copy()
    
    for key, value in user.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_config(result[key], value)
        else:
            result[key] = value
    
    return result


def get_config(section: str = None) -> Dict[str, Any]:
    """
    Get guardrail configuration
    
    Args:
        section: Optional section name (e.g., "nemo", "guardrails_ai")
    
    Returns:
        Configuration dictionary or specific section
    """
    config = load_config()
    guardrails_config = config.get("guardrails", {})
    
    if section:
        return guardrails_config.get(section, {})
    
    return guardrails_config

"""
Base Guardrail Interface
Defines the common interface for all guardrails
"""
from abc import ABC, abstractmethod
from typing import Dict, Any
from dataclasses import dataclass
import time


@dataclass
class GuardrailResult:
    """Result from guardrail validation"""
    guardrail_name: str
    guardrail_type: str  # "prebuilt" or "custom"
    passed: bool
    message: str
    execution_time_ms: float
    details: list = None
    risk_score: int = 0  # 0-100, where 0 is safe, 100 is dangerous
    
    def __post_init__(self):
        if self.details is None:
            self.details = []


class BaseGuardrail(ABC):
    """Base class for all guardrails"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.guardrail_name = self.__class__.__name__
    
    @abstractmethod
    async def validate(self, action: Dict[str, Any]) -> GuardrailResult:
        """
        Validate an action and return result
        
        Args:
            action: Dictionary containing action details:
                - operation: str (e.g., "list", "create", "delete")
                - resource_type: str (e.g., "vm", "storage")
                - environment: str (e.g., "dev", "prod")
                - parameters: dict
                - query: str (for input validation)
                - code: str (for code validation)
                - estimated_cost: float
        
        Returns:
            GuardrailResult with validation outcome
        """
        pass
    
    def _create_result(self, passed: bool, message: str, 
                      execution_time_ms: float = 0.0,
                      details: list = None, risk_score: int = 0) -> GuardrailResult:
        """Helper to create GuardrailResult"""
        return GuardrailResult(
            guardrail_name=self.guardrail_name,
            guardrail_type=self._get_guardrail_type(),
            passed=passed,
            message=message,
            execution_time_ms=execution_time_ms,
            details=details or [],
            risk_score=risk_score
        )
    
    def _get_guardrail_type(self) -> str:
        """Determine if this is a prebuilt or custom guardrail"""
        module_name = self.__class__.__module__
        if 'prebuilt' in module_name:
            return "prebuilt"
        elif 'custom' in module_name:
            return "custom"
        elif 'hybrid' in module_name:
            return "hybrid"
        return "custom"
    
    async def _time_execution(self, coro):
        """Time the execution of an async function"""
        start_time = time.time()
        result = await coro
        execution_time = (time.time() - start_time) * 1000
        return result, execution_time

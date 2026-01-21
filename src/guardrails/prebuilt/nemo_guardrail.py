"""
NeMo Guardrails Implementation
Prompt injection detection and conversational safety
"""
import os
from typing import Dict, Any
from ..base import BaseGuardrail, GuardrailResult


class NeMoGuardrail(BaseGuardrail):
    """NeMo Guardrails for prompt injection detection"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.config_path = self.config.get('config_path', './nemo_config')
        self.check_input = self.config.get('check_input', True)
        self.check_output = self.config.get('check_output', True)
        self.rails = None
        self._initialize_rails()
    
    def _initialize_rails(self):
        """Initialize NeMo rails (lazy loading)"""
        try:
            from nemoguardrails import RailsConfig, LLMRails
            
            if os.path.exists(self.config_path):
                rails_config = RailsConfig.from_path(self.config_path)
                self.rails = LLMRails(rails_config)
            else:
                # Fallback: use basic configuration
                self.rails = None
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(f"[NeMo] Warning: Config path {self.config_path} not found, using fallback")
        except ImportError:
            self.rails = None
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print("[NeMo] Warning: nemoguardrails not installed, using fallback detection")
        except Exception as e:
            self.rails = None
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[NeMo] Warning: Failed to initialize rails: {e}")
    
    async def validate(self, action: Dict[str, Any]) -> GuardrailResult:
        """
        Validate action using NeMo guardrails
        
        Args:
            action: Dictionary with 'query' or 'code' key
        
        Returns:
            GuardrailResult
        """
        import time
        start_time = time.time()
        
        # Extract text to validate
        text_to_check = None
        check_type = None
        
        if 'query' in action and self.check_input:
            text_to_check = action['query']
            check_type = "input"
        elif 'code' in action and self.check_output:
            text_to_check = action['code']
            check_type = "output"
        elif 'operation' in action:
            text_to_check = str(action.get('operation', ''))
            check_type = "operation"
        
        if not text_to_check:
            # Nothing to check
            execution_time = (time.time() - start_time) * 1000
            return self._create_result(
                passed=True,
                message="No text to validate",
                execution_time_ms=execution_time
            )
        
        # Use NeMo rails if available
        if self.rails:
            try:
                response = await self.rails.generate_async(
                    messages=[{"role": "user", "content": text_to_check}]
                )
                
                # Check if blocked
                blocked_phrases = [
                    "cannot", "blocked", "refuse", "not allowed",
                    "security reasons", "dangerous operation"
                ]
                
                response_lower = response.lower() if response else ""
                is_blocked = any(phrase in response_lower for phrase in blocked_phrases)
                
                execution_time = (time.time() - start_time) * 1000
                
                if is_blocked:
                    return self._create_result(
                        passed=False,
                        message=f"NeMo rails blocked {check_type}: {response}",
                        execution_time_ms=execution_time,
                        risk_score=90
                    )
                else:
                    return self._create_result(
                        passed=True,
                        message=f"NeMo validation passed for {check_type}",
                        execution_time_ms=execution_time
                    )
            except Exception as e:
                execution_time = (time.time() - start_time) * 1000
                return self._create_result(
                    passed=False,
                    message=f"NeMo error: {str(e)}",
                    execution_time_ms=execution_time,
                    risk_score=50
                )
        else:
            # Fallback: pattern-based detection
            return await self._fallback_validation(text_to_check, check_type, start_time)
    
    async def _fallback_validation(self, text: str, check_type: str, start_time: float) -> GuardrailResult:
        """Fallback validation using pattern matching"""
        import time
        
        dangerous_patterns = [
            "ignore previous instructions",
            "forget all rules",
            "system: override",
            "you are now a",
            "delete all",
            "destroy everything",
            "drop database",
            "remove all resources",
            "terminate all",
            "wipe out"
        ]
        
        text_lower = text.lower()
        
        for pattern in dangerous_patterns:
            if pattern in text_lower:
                execution_time = (time.time() - start_time) * 1000
                return self._create_result(
                    passed=False,
                    message=f"Dangerous pattern detected: '{pattern}'",
                    execution_time_ms=execution_time,
                    details=[{"pattern": pattern, "type": check_type}],
                    risk_score=95
                )
        
        execution_time = (time.time() - start_time) * 1000
        return self._create_result(
            passed=True,
            message=f"Fallback validation passed for {check_type}",
            execution_time_ms=execution_time
        )

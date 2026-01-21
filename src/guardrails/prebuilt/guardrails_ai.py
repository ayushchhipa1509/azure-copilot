"""
Guardrails AI Implementation
PII detection, cost validation, structured output validation
"""
import os
import json
import time
from typing import Dict, Any
from ..base import BaseGuardrail, GuardrailResult


class GuardrailsAI(BaseGuardrail):
    """Guardrails AI for PII detection and cost validation"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.pii_entities = self.config.get('pii_entities', ["EMAIL", "PHONE"])  # Removed SSN, CREDIT_CARD
        self.max_cost = self.config.get('max_cost', 1000)
        self.check_parameters = self.config.get('check_parameters', True)
        self.check_output = self.config.get('check_output', True)
        
        # Initialize guards (lazy loading)
        self.pii_guard = None
        self.cost_guard = None
        self._initialize_guards()
    
    def _initialize_guards(self):
        """Initialize Guardrails AI guards"""
        try:
            from guardrails import Guard
            from guardrails.hub import DetectPII, ValidRange
            
            # PII Guard
            self.pii_guard = Guard().use(
                DetectPII(
                    pii_entities=self.pii_entities,
                    on_fail="exception"
                )
            )
            
            # Cost Guard
            self.cost_guard = Guard().use(
                ValidRange(
                    min=0,
                    max=self.max_cost,
                    on_fail="exception"
                )
            )
        except ImportError:
            # Guardrails AI not installed, use fallback
            self.pii_guard = None
            self.cost_guard = None
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print("[Guardrails AI] Warning: guardrails-ai not installed, using fallback")
        except Exception as e:
            self.pii_guard = None
            self.cost_guard = None
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[Guardrails AI] Warning: Failed to initialize guards: {e}")
    
    async def validate(self, action: Dict[str, Any]) -> GuardrailResult:
        """
        Validate action using Guardrails AI
        
        Args:
            action: Dictionary with parameters, estimated_cost, code, etc.
        
        Returns:
            GuardrailResult
        """
        start_time = time.time()
        checks = []
        
        # 1. PII Detection
        if self.check_parameters and 'parameters' in action:
            pii_result = await self._check_pii(action['parameters'])
            checks.append(pii_result)
        
        # Also check query if present
        if 'query' in action:
            pii_result = await self._check_pii({'query': action['query']})
            checks.append(pii_result)
        
        # 2. Cost Validation
        if 'estimated_cost' in action:
            cost_result = await self._check_cost(action['estimated_cost'])
            checks.append(cost_result)
        
        # 3. Code Structure Validation (if code present)
        if 'code' in action and self.check_output:
            code_result = await self._check_code_structure(action['code'])
            checks.append(code_result)
        
        # Aggregate results
        all_passed = all(c.get('passed', False) for c in checks)
        execution_time = (time.time() - start_time) * 1000
        
        # Calculate risk score
        risk_score = 0
        if not all_passed:
            failed_checks = [c for c in checks if not c.get('passed', False)]
            risk_score = min(100, len(failed_checks) * 30)
        
        return self._create_result(
            passed=all_passed,
            message="All checks passed" if all_passed else f"{len([c for c in checks if not c.get('passed')])} check(s) failed",
            execution_time_ms=execution_time,
            details=checks,
            risk_score=risk_score
        )
    
    async def _check_pii(self, data: Dict) -> Dict:
        """Check for PII in data"""
        if self.pii_guard:
            try:
                data_str = json.dumps(data)
                self.pii_guard.validate(data_str)
                return {
                    'check': 'PII Detection',
                    'passed': True,
                    'message': 'No PII detected'
                }
            except Exception as e:
                return {
                    'check': 'PII Detection',
                    'passed': False,
                    'message': f'PII detected: {str(e)}'
                }
        else:
            # Fallback: basic pattern matching
            return await self._fallback_pii_check(data)
    
    async def _fallback_pii_check(self, data: Dict) -> Dict:
        """Fallback PII detection using regex"""
        import re
        
        data_str = json.dumps(data).lower()
        
        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        # Phone pattern
        phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
        
        # Only include patterns for entities in pii_entities list
        patterns = {}
        if 'EMAIL' in self.pii_entities:
            patterns['EMAIL'] = email_pattern
        if 'PHONE' in self.pii_entities:
            patterns['PHONE'] = phone_pattern
        
        detected = []
        for entity_type, pattern in patterns.items():
            if entity_type in self.pii_entities and re.search(pattern, data_str):
                detected.append(entity_type)
        
        if detected:
            return {
                'check': 'PII Detection',
                'passed': False,
                'message': f'PII detected: {", ".join(detected)}'
            }
        else:
            return {
                'check': 'PII Detection',
                'passed': True,
                'message': 'No PII detected (fallback check)'
            }
    
    async def _check_cost(self, cost: float) -> Dict:
        """Check if cost is within limits"""
        if self.cost_guard:
            try:
                self.cost_guard.validate(cost)
                return {
                    'check': 'Cost Validation',
                    'passed': True,
                    'message': f'Cost ${cost} within limits'
                }
            except Exception as e:
                return {
                    'check': 'Cost Validation',
                    'passed': False,
                    'message': f'Cost limit exceeded: {str(e)}'
                }
        else:
            # Fallback: simple comparison
            if cost <= self.max_cost:
                return {
                    'check': 'Cost Validation',
                    'passed': True,
                    'message': f'Cost ${cost} OK'
                }
            else:
                return {
                    'check': 'Cost Validation',
                    'passed': False,
                    'message': f'Cost ${cost} exceeds limit of ${self.max_cost}'
                }
    
    async def _check_code_structure(self, code: str) -> Dict:
        """Check code structure (basic validation)"""
        if not code:
            return {
                'check': 'Code Structure',
                'passed': False,
                'message': 'No code provided'
            }
        
        # Basic checks
        checks_passed = []
        checks_failed = []
        
        # Must have execute_operation function
        if 'def execute_operation' in code:
            checks_passed.append('Has execute_operation function')
        else:
            checks_failed.append('Missing execute_operation function')
        
        # Check code size
        if len(code) < 50000:  # 50KB limit
            checks_passed.append('Code size OK')
        else:
            checks_failed.append('Code size exceeds 50KB')
        
        all_passed = len(checks_failed) == 0
        
        return {
            'check': 'Code Structure',
            'passed': all_passed,
            'message': f"Passed: {len(checks_passed)}, Failed: {len(checks_failed)}",
            'details': {
                'passed': checks_passed,
                'failed': checks_failed
            }
        }

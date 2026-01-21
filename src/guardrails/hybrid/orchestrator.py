"""
Hybrid Guardrail Orchestrator
Coordinates multiple guardrails with configurable execution modes
"""
import os
import asyncio
import time
from typing import Dict, Any, List
from ..base import BaseGuardrail, GuardrailResult
from ..config import get_config


class HybridOrchestrator(BaseGuardrail):
    """Orchestrates multiple guardrails"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.enabled_guardrails = self.config.get('enabled_guardrails', ['nemo', 'guardrails_ai', 'custom'])
        self.execution_mode = self.config.get('execution_mode', 'sequential')  # sequential or parallel
        self.fail_fast = self.config.get('fail_fast', False)
        
        # Initialize guardrails
        self.guardrails = self._initialize_guardrails()
    
    def _initialize_guardrails(self) -> List[tuple]:
        """Initialize all enabled guardrails"""
        guardrails = []
        guardrail_config = get_config()
        
        for gr_name in self.enabled_guardrails:
            try:
                gr_config = guardrail_config.get(f'{gr_name}_config', {})
                
                if gr_name == 'nemo':
                    from ..prebuilt.nemo_guardrail import NeMoGuardrail
                    guardrail = NeMoGuardrail(gr_config)
                    guardrails.append(('nemo', guardrail))
                
                elif gr_name == 'guardrails_ai':
                    from ..prebuilt.guardrails_ai import GuardrailsAI
                    guardrail = GuardrailsAI(gr_config)
                    guardrails.append(('guardrails_ai', guardrail))
                
                elif gr_name == 'custom':
                    from ..custom.cloud_guardrail import CustomCloudGuardrail
                    guardrail = CustomCloudGuardrail(gr_config)
                    guardrails.append(('custom', guardrail))
                
                else:
                    if os.getenv("DEBUG_AGENT", "").lower() == "true":
                        print(f"[Hybrid] Warning: Unknown guardrail '{gr_name}', skipping")
            
            except Exception as e:
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(f"[Hybrid] Error initializing guardrail '{gr_name}': {e}")
                continue
        
        return guardrails
    
    async def validate(self, action: Dict[str, Any]) -> GuardrailResult:
        """
        Execute all enabled guardrails
        
        Args:
            action: Action dictionary to validate
        
        Returns:
            GuardrailResult with aggregated results
        """
        start_time = time.time()
        
        if not self.guardrails:
            execution_time = (time.time() - start_time) * 1000
            return self._create_result(
                passed=True,
                message="No guardrails enabled",
                execution_time_ms=execution_time
            )
        
        if self.execution_mode == 'parallel':
            results = await self._execute_parallel(action)
        else:
            results = await self._execute_sequential(action)
        
        # Aggregate results
        all_passed = all(r.passed for r in results)
        total_guardrails = len(self.guardrails)
        guardrails_passed = sum(1 for r in results if r.passed)
        
        # Calculate overall risk score (max of all)
        max_risk_score = max((r.risk_score for r in results), default=0)
        
        execution_time = (time.time() - start_time) * 1000
        
        # Create aggregated details
        details = []
        for name, result in zip([name for name, _ in self.guardrails], results):
            details.append({
                'guardrail': name,
                'passed': result.passed,
                'message': result.message,
                'risk_score': result.risk_score,
                'execution_time_ms': result.execution_time_ms,
                'details': result.details
            })
        
        return self._create_result(
            passed=all_passed,
            message=f"{guardrails_passed}/{total_guardrails} guardrails passed",
            execution_time_ms=execution_time,
            details=details,
            risk_score=max_risk_score
        )
    
    async def _execute_sequential(self, action: Dict[str, Any]) -> List[GuardrailResult]:
        """Execute guardrails sequentially"""
        results = []
        
        for name, guardrail in self.guardrails:
            try:
                result = await guardrail.validate(action)
                results.append(result)
                
                # Fail fast if enabled
                if self.fail_fast and not result.passed:
                    if os.getenv("DEBUG_AGENT", "").lower() == "true":
                        print(f"[Hybrid] Fail-fast: Stopping after {name} failed")
                    break
            
            except Exception as e:
                # Create error result
                error_result = GuardrailResult(
                    guardrail_name=name,
                    guardrail_type="unknown",
                    passed=False,
                    message=f"Error: {str(e)}",
                    execution_time_ms=0.0,
                    risk_score=100
                )
                results.append(error_result)
                
                if self.fail_fast:
                    break
        
        return results
    
    async def _execute_parallel(self, action: Dict[str, Any]) -> List[GuardrailResult]:
        """Execute guardrails in parallel"""
        tasks = []
        
        for name, guardrail in self.guardrails:
            task = guardrail.validate(action)
            tasks.append(task)
        
        # Execute all in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                name = self.guardrails[i][0]
                error_result = GuardrailResult(
                    guardrail_name=name,
                    guardrail_type="unknown",
                    passed=False,
                    message=f"Error: {str(result)}",
                    execution_time_ms=0.0,
                    risk_score=100
                )
                processed_results.append(error_result)
            else:
                processed_results.append(result)
        
        return processed_results

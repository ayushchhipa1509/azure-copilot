"""
Guardrail Middleware
Integration layer between agent nodes and guardrails
"""
import os
import asyncio
from typing import Dict, Any, Tuple
from src.core.agent_state import AgentState
from src.guardrails.config import get_config
from src.guardrails.hybrid.orchestrator import HybridOrchestrator
from src.guardrails.prebuilt.nemo_guardrail import NeMoGuardrail
from src.guardrails.prebuilt.guardrails_ai import GuardrailsAI
from src.guardrails.custom.cloud_guardrail import CustomCloudGuardrail
from src.guardrails.custom.code_validator import CodeValidator


class GuardrailMiddleware:
    """Middleware for integrating guardrails into agent workflow"""

    def __init__(self, runtime_config: dict = None):
        """
        Initialize guardrail middleware

        Args:
            runtime_config: Optional runtime configuration to override file config
        """
        if runtime_config is None:
            self.config = get_config()
        else:
            self.config = runtime_config

        self.use_hybrid = self.config.get('hybrid', {}).get('enabled', False)

        # Initialize orchestrator or individual guardrails
        if self.use_hybrid:
            self.orchestrator = HybridOrchestrator(
                self.config.get('hybrid', {}))
            self.individual_guardrails = None
        else:
            self.orchestrator = None
            self.individual_guardrails = self._initialize_individual_guardrails()

    def _initialize_individual_guardrails(self) -> Dict[str, Any]:
        """Initialize individual guardrails"""
        guardrails = {}

        # NeMo
        if self.config.get('nemo', {}).get('enabled', False):
            guardrails['nemo'] = NeMoGuardrail(self.config.get('nemo', {}))

        # Guardrails AI
        if self.config.get('guardrails_ai', {}).get('enabled', False):
            guardrails['guardrails_ai'] = GuardrailsAI(
                self.config.get('guardrails_ai', {}))

        # Custom Cloud
        if self.config.get('custom_cloud', {}).get('enabled', False):
            guardrails['custom'] = CustomCloudGuardrail(
                self.config.get('custom_cloud', {}))

        return guardrails

    async def validate_input(self, user_query: str) -> Tuple[bool, str]:
        """Validate user query before parser"""
        action = {
            'operation': 'parse',
            'query': user_query,
            'parameters': {}
        }

        if self.orchestrator:
            result = await self.orchestrator.validate(action)
            return result.passed, result.message

        # Individual guardrail checks
        if 'nemo' in self.individual_guardrails:
            result = await self.individual_guardrails['nemo'].validate(action)
            if not result.passed:
                return False, result.message

        if 'guardrails_ai' in self.individual_guardrails:
            result = await self.individual_guardrails['guardrails_ai'].validate(action)
            if not result.passed:
                return False, result.message

        if 'custom' in self.individual_guardrails:
            result = await self.individual_guardrails['custom'].validate(action)
            if not result.passed:
                return False, result.message

        return True, "Input validation passed"

    async def validate_intent(self, state: AgentState) -> Tuple[bool, str]:
        """Validate parsed intent after parser"""
        action = {
            'operation': state.get('intent', ''),
            'resource_type': state.get('resource_type', ''),
            'environment': state.get('parameters', {}).get('environment', 'dev'),
            'region': state.get('parameters', {}).get('region', ''),
            'parameters': state.get('parameters', {}),
            'estimated_cost': state.get('parameters', {}).get('estimated_cost', 0.0)
        }

        if self.orchestrator:
            result = await self.orchestrator.validate(action)
            return result.passed, result.message

        # Individual checks
        if 'custom' in self.individual_guardrails:
            result = await self.individual_guardrails['custom'].validate(action)
            if not result.passed:
                return False, result.message

        if 'guardrails_ai' in self.individual_guardrails:
            result = await self.individual_guardrails['guardrails_ai'].validate(action)
            if not result.passed:
                return False, result.message

        return True, "Intent validation passed"

    async def validate_code(self, state: AgentState) -> Tuple[bool, str]:
        """Validate generated code before execution"""
        code = state.get('generated_code', '')
        if not code:
            return False, "No code generated"

        action = {
            'operation': 'execute',
            'code': code,
            'intent': state.get('intent', ''),
            'resource_type': state.get('resource_type', ''),
            'parameters': state.get('parameters', {})
        }

        # Code validator
        code_validator = CodeValidator(self.config.get(
            'custom_cloud', {}).get('sandbox', {}))
        result = await code_validator.validate(action)
        if not result.passed:
            return False, result.message

        # Other guardrails
        if self.orchestrator:
            result = await self.orchestrator.validate(action)
            return result.passed, result.message

        # Individual checks
        if 'nemo' in self.individual_guardrails:
            result = await self.individual_guardrails['nemo'].validate(action)
            if not result.passed:
                return False, result.message

        if 'guardrails_ai' in self.individual_guardrails:
            result = await self.individual_guardrails['guardrails_ai'].validate(action)
            if not result.passed:
                return False, result.message

        return True, "Code validation passed"

    async def validate_result(self, state: AgentState) -> Tuple[bool, str]:
        """Validate execution result"""
        action = {
            'operation': state.get('intent', ''),
            'result': state.get('execution_result'),
            'parameters': state.get('parameters', {})
        }

        if self.orchestrator:
            result = await self.orchestrator.validate(action)
            return result.passed, result.message

        # Individual checks
        if 'guardrails_ai' in self.individual_guardrails:
            result = await self.individual_guardrails['guardrails_ai'].validate(action)
            if not result.passed:
                return False, result.message

        return True, "Result validation passed"

    def validate_input_node(self, state: AgentState) -> AgentState:
        """Synchronous wrapper for input validation (for LangGraph)"""
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print("[GUARDRAIL] Validating input...")

        try:
            passed, message = asyncio.run(
                self.validate_input(state.get('user_query', '')))
            if not passed:
                state['error'] = f"Input validation failed: {message}"
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(f"[GUARDRAIL] Input validation failed: {message}")
        except Exception as e:
            state['error'] = f"Guardrail error: {str(e)}"
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[GUARDRAIL] Error: {e}")

        return state

    def validate_intent_node(self, state: AgentState) -> AgentState:
        """Synchronous wrapper for intent validation"""
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print("[GUARDRAIL] Validating intent...")

        try:
            passed, message = asyncio.run(self.validate_intent(state))
            if not passed:
                state['error'] = f"Intent validation failed: {message}"
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(f"[GUARDRAIL] Intent validation failed: {message}")
        except Exception as e:
            state['error'] = f"Guardrail error: {str(e)}"
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[GUARDRAIL] Error: {e}")

        return state

    def validate_code_node(self, state: AgentState) -> AgentState:
        """Synchronous wrapper for code validation"""
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print("[GUARDRAIL] Validating code...")

        try:
            passed, message = asyncio.run(self.validate_code(state))
            if not passed:
                state['error'] = f"Code validation failed: {message}"
                state['execution_error'] = message
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(f"[GUARDRAIL] Code validation failed: {message}")
        except Exception as e:
            state['error'] = f"Guardrail error: {str(e)}"
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[GUARDRAIL] Error: {e}")

        return state

    def validate_result_node(self, state: AgentState) -> AgentState:
        """Synchronous wrapper for result validation"""
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print("[GUARDRAIL] Validating result...")

        try:
            passed, message = asyncio.run(self.validate_result(state))
            if not passed:
                # Log warning but don't block (result is already computed)
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(f"[GUARDRAIL] Result validation warning: {message}")
        except Exception as e:
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[GUARDRAIL] Error: {e}")

        return state

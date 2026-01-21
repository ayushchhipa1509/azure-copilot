"""
Agent State Definition
TypedDict for managing agent state across nodes
"""
from typing import TypedDict, Optional, List, Dict, Any, Callable


class AgentState(TypedDict):
    """State passed between agent nodes"""
    user_query: str
    intent: Optional[str]
    resource_type: Optional[str]
    action: Optional[str]
    parameters: Dict[str, Any]
    plan: Optional[str]
    required_operations: List[str]
    azure_apis_needed: List[str]
    generated_code: Optional[str]
    code_explanation: Optional[str]
    execution_result: Optional[Any]
    execution_error: Optional[str]
    formatted_output: Optional[str]
    error: Optional[str]
    _status_callback: Optional[Callable[[str], None]]

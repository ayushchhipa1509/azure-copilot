"""
Agent Graph
LangGraph workflow for Azure resource management chatbot
"""
import os
from typing import Literal
from langgraph.graph import StateGraph, END
from src.core.agent_state import AgentState
from src.agent.nodes.parser_node import parser_node
from src.agent.nodes.planner_node import planner_node
from src.agent.nodes.coding_node import coding_node
from src.agent.nodes.executor_node import executor_node
from src.agent.nodes.presenter_node import presenter_node
from src.agent.middleware.guardrail_middleware import GuardrailMiddleware


def should_continue(state: AgentState) -> Literal["planner", "coding", "executor", "presenter", END]:
    """Route based on state"""
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[ROUTING] Checking state for routing...")
        print(f"[ROUTING] error: {state.get('error')}")
        print(f"[ROUTING] intent: {state.get('intent')}")
        print(f"[ROUTING] plan: {state.get('plan')}")
        print(f"[ROUTING] generated_code: {bool(state.get('generated_code'))}")
        print(f"[ROUTING] execution_result: {state.get('execution_result')}")
        print(f"[ROUTING] execution_error: {state.get('execution_error')}")

    if state.get("error"):
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[ROUTING] -> END (error present)")
        return END
    if not state.get("intent"):
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[ROUTING] -> END (no intent)")
        return END
    if not state.get("plan"):
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[ROUTING] -> planner (no plan)")
        return "planner"
    if not state.get("generated_code"):
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[ROUTING] -> coding (no code)")
        return "coding"
    if state.get("execution_result") is None and not state.get("execution_error"):
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[ROUTING] -> executor (needs execution)")
        return "executor"
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[ROUTING] -> presenter (final formatting)")
    return "presenter"


def run_agent(user_query: str, status_callback=None, guardrail_config: dict = None) -> dict:
    """Run the agent with user query"""
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print("\n" + "="*80)
        print("[AGENT] Starting agent execution")
        print(f"[AGENT] user_query: {user_query}")
        print("="*80 + "\n")

    # Initialize guardrail middleware with runtime config if provided
    if guardrail_config is None:
        from src.guardrails.config import get_config
        guardrail_config = get_config()
    else:
        # Ensure guardrail_config has the right structure
        # If it's already the guardrails section, use it directly
        if 'enabled' in guardrail_config:
            pass  # Already in correct format
        else:
            # Wrap in guardrails key if needed
            guardrail_config = guardrail_config.get('guardrails', guardrail_config)
    
    guardrails = GuardrailMiddleware(guardrail_config)
    guardrails_enabled = guardrail_config.get('enabled', True) if guardrail_config else True
    
    # Validate input BEFORE creating state
    guardrail_state = AgentState({
        "user_query": user_query,
        "intent": None,
        "resource_type": None,
        "action": None,
        "parameters": {},
        "plan": None,
        "required_operations": [],
        "azure_apis_needed": [],
        "generated_code": None,
        "code_explanation": None,
        "execution_result": None,
        "execution_error": None,
        "formatted_output": None,
        "error": None,
        "_status_callback": status_callback
    })
    
    if guardrails_enabled:
        guardrail_state = guardrails.validate_input_node(guardrail_state)
        if guardrail_state.get("error"):
            return {
                "output": None,
                "error": guardrail_state.get("error"),
                "result": None
            }

    # Initialize state
    initial_state: AgentState = {
        "user_query": user_query,
        "intent": None,
        "resource_type": None,
        "action": None,
        "parameters": {},
        "plan": None,
        "required_operations": [],
        "azure_apis_needed": [],
        "generated_code": None,
        "code_explanation": None,
        "execution_result": None,
        "execution_error": None,
        "formatted_output": None,
        "error": None,
        "_status_callback": status_callback
    }

    if status_callback:
        status_callback("🔍 Parsing your request...")

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[AGENT] Initial state: {initial_state}")
        print(f"[AGENT] Building graph...")

    # Build graph
    workflow = StateGraph(AgentState)

    # Add nodes (with guardrail validation if enabled)
    if guardrails_enabled:
        workflow.add_node("input_guardrail", guardrails.validate_input_node)
        workflow.add_node("parser", parser_node)
        workflow.add_node("intent_guardrail", guardrails.validate_intent_node)
        workflow.add_node("planner", planner_node)
        workflow.add_node("coding", coding_node)
        workflow.add_node("code_guardrail", guardrails.validate_code_node)
        workflow.add_node("executor", executor_node)
        workflow.add_node("result_guardrail", guardrails.validate_result_node)
        workflow.add_node("presenter", presenter_node)
        
        # Set entry point
        workflow.set_entry_point("input_guardrail")
        
        # Add edges with guardrails
        workflow.add_edge("input_guardrail", "parser")
        workflow.add_edge("parser", "intent_guardrail")
        workflow.add_edge("intent_guardrail", "planner")
        workflow.add_edge("planner", "coding")
        workflow.add_edge("coding", "code_guardrail")
        workflow.add_edge("code_guardrail", "executor")
        workflow.add_edge("executor", "result_guardrail")
        workflow.add_edge("result_guardrail", "presenter")
        workflow.add_edge("presenter", END)
    else:
        # Original flow without guardrails
        workflow.add_node("parser", parser_node)
        workflow.add_node("planner", planner_node)
        workflow.add_node("coding", coding_node)
        workflow.add_node("executor", executor_node)
        workflow.add_node("presenter", presenter_node)
        
        # Set entry point
        workflow.set_entry_point("parser")
        
        # Add edges
        workflow.add_edge("parser", "planner")
        workflow.add_edge("planner", "coding")
        workflow.add_edge("coding", "executor")
        workflow.add_edge("executor", "presenter")
        workflow.add_edge("presenter", END)

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[AGENT] Graph built, compiling...")

    # Compile and run
    app = workflow.compile()

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[AGENT] Graph compiled, invoking...")
        print(
            f"[AGENT] Flow: parser -> planner -> coding -> executor -> presenter -> END\n")

    final_state = app.invoke(initial_state)

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print("\n" + "="*80)
        print("[AGENT] Agent execution completed")
        print(f"[AGENT] Final state keys: {list(final_state.keys())}")
        print(
            f"[AGENT] formatted_output type: {type(final_state.get('formatted_output'))}")
        print(
            f"[AGENT] error: {final_state.get('error') or final_state.get('execution_error')}")
        print("="*80 + "\n")

    return {
        "output": final_state.get("formatted_output"),
        "error": final_state.get("error") or final_state.get("execution_error"),
        "result": final_state.get("execution_result")
    }

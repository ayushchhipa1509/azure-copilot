"""
Executor Node
Executes generated Python code safely
"""
import os
import traceback
from src.core.agent_state import AgentState
from src.services.azure.resources import get_azure_credentials, get_subscription_id
from src.guardrails.custom.code_sandbox import CodeSandbox
from src.guardrails.config import get_config


def executor_node(state: AgentState) -> AgentState:
    """Execute generated code"""
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print("="*80)
        print("[NODE: executor_node] START")
        print(
            f"[INPUT] generated_code present: {bool(state.get('generated_code'))}")

    # Update status if callback available
    if state.get("_status_callback"):
        state["_status_callback"]("⚡ Executing operations...")

    if not state.get("generated_code"):
        state["execution_error"] = "No code generated"
        state["execution_result"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] ERROR: No code to execute")
            print("[NODE: executor_node] END (error)")
            print("="*80 + "\n")
        return state

    try:
        # Prepare execution environment
        credential = get_azure_credentials()
        subscription_id = get_subscription_id()
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[EXEC] credential obtained: {credential is not None}")
            print(f"[EXEC] subscription_id: {subscription_id}")

        # Safe execution globals
        exec_globals = {
            "__builtins__": __builtins__,
            "credential": credential,
            "subscription_id": subscription_id,
        }

        # Add parameters and user_query if available
        if "parameters" in state:
            exec_globals["parameters"] = state.get("parameters", {})
        if "user_query" in state:
            exec_globals["user_query"] = state.get("user_query", "")

        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[EXEC] executing code...")
            print(f"[EXEC] code to execute:\n{state['generated_code']}")

        # Execute the code using sandbox (replaces unsafe exec())
        sandbox_config = get_config('custom_cloud').get('sandbox', {})
        sandbox = CodeSandbox(sandbox_config)
        
        sandbox_result = sandbox.execute_safely(
            code=state["generated_code"],
            globals=exec_globals,
            timeout=sandbox_config.get('timeout_seconds', 60),
            max_memory_mb=sandbox_config.get('max_memory_mb', 512)
        )
        
        if not sandbox_result.success:
            raise Exception(f"Sandbox execution failed: {sandbox_result.error}")
        
        # Update exec_globals with sandbox result
        exec_globals.update(sandbox_result.globals)

        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[EXEC] code executed successfully")
            print(
                f"[EXEC] available functions: {[k for k, v in exec_globals.items() if callable(v) and not k.startswith('_')]}")

        # Call the function
        if "execute_operation" in exec_globals:
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[EXEC] calling execute_operation...")
            result = exec_globals["execute_operation"](
                credential, subscription_id)
            state["execution_result"] = result
            state["execution_error"] = None
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[EXEC] function executed successfully")
                print(f"[EXEC] result type: {type(result)}")
                if isinstance(result, list):
                    print(f"[EXEC] result length: {len(result)}")
                    if len(result) > 0:
                        print(
                            f"[EXEC] result preview (first item): {result[0] if isinstance(result[0], dict) else str(result[0])[:200]}")
                elif isinstance(result, dict):
                    print(f"[EXEC] result keys: {list(result.keys())}")
        else:
            raise ValueError(
                "execute_operation function not found in generated code")

    except Exception as e:
        error_msg = f"{str(e)}\n\nTraceback:\n{traceback.format_exc()}"
        state["execution_error"] = error_msg
        state["execution_result"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] ERROR: Execution error: {str(e)}")
            print(f"[OUTPUT] Full Traceback:\n{traceback.format_exc()}")
            print(
                f"[OUTPUT] Code that failed:\n{state.get('generated_code', 'N/A')}")

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(
            f"[OUTPUT] execution_result present: {bool(state.get('execution_result'))}")
        print(f"[OUTPUT] execution_error: {state.get('execution_error')}")
        print("[NODE: executor_node] END" +
              (" (error)" if state.get('execution_error') else ""))
        print("="*80 + "\n")

    return state

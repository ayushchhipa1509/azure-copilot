"""
Planner Node
Generates execution plan based on parsed query
"""
import json
import os
from src.core.agent_state import AgentState
from src.services.llm.client import get_llm_client
from src.prompts.planner_prompt import get_planner_prompt


def planner_node(state: AgentState) -> AgentState:
    """Generate execution plan"""
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print("="*80)
        print("[NODE: planner_node] START")
        print(f"[INPUT] user_query: {state.get('user_query')}")
        print(f"[INPUT] intent: {state.get('intent')}")
        print(f"[INPUT] resource_type: {state.get('resource_type')}")
        print(f"[INPUT] action: {state.get('action')}")

    # Update status if callback available
    if state.get("_status_callback"):
        state["_status_callback"]("📋 Planning execution strategy...")

    try:
        client, provider, model_name = get_llm_client()
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[LLM] provider={provider}")
        prompt = get_planner_prompt(
            state["user_query"],
            state.get("intent", "LIST"),
            state.get("resource_type", "ALL"),
            state.get("parameters", {})
        )
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[LLM] prompt length: {len(prompt)} chars")
            print(f"[LLM] prompt preview: {prompt[:200]}...")

        # Get model name (Hugging Face or fallback)
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[LLM] model: {model_name}")
            print(f"[LLM] calling API...")

        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1
        )
        result_text = response.choices[0].message.content.strip(
        ) if response.choices[0].message else None

        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(
                f"[LLM] response received: {len(result_text) if result_text else 0} chars")
            if result_text:
                print(f"[LLM] response preview: {result_text[:300]}...")

        if result_text:
            result_text = result_text.strip()
            if result_text.startswith("```json"):
                result_text = result_text[7:]
            if result_text.startswith("```"):
                result_text = result_text[3:]
            if result_text.endswith("```"):
                result_text = result_text[:-3]
            result_text = result_text.strip()

            parsed = json.loads(result_text)
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"[PARSED] raw JSON: {parsed}")
            state["plan"] = parsed.get(
                "plan", f"Execute query '{state['user_query']}'")
            state["required_operations"] = parsed.get(
                "required_operations", ["Execute query"])
            state["azure_apis_needed"] = parsed.get("azure_apis_needed", [])
        else:
            raise ValueError("No response from LLM")

    except Exception as e:
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] ERROR: Planning error: {str(e)}")
        # Fallback plan
        state["plan"] = f"Basic plan: Execute query '{state['user_query']}'"
        state["required_operations"] = ["Execute query"]
        state["azure_apis_needed"] = []
        state["error"] = f"Planning error: {str(e)}"

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[OUTPUT] plan: {state.get('plan', '')}")
        print(
            f"[OUTPUT] required_operations: {state.get('required_operations', [])}")
        print(
            f"[OUTPUT] azure_apis_needed: {state.get('azure_apis_needed', [])}")
        print(f"[OUTPUT] error: {state.get('error')}")
        print("[NODE: planner_node] END (fallback)" if state.get(
            'error') else "[NODE: planner_node] END")
        print("="*80 + "\n")

    return state

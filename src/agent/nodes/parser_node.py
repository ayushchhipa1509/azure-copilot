"""
Parser Node
Extracts intent, resource type, and action from user query
"""
import json
import os
import re
from src.core.agent_state import AgentState
from src.services.llm.client import get_llm_client
from src.prompts.parser_prompt import get_parser_prompt


def parser_node(state: AgentState) -> AgentState:
    """Parse user query to extract intent and parameters"""
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print("="*80)
        print("[NODE: parser_node] START")
        print(f"[INPUT] user_query: {state.get('user_query')}")
        print(f"[INPUT] intent: {state.get('intent')}")
        print(f"[INPUT] resource_type: {state.get('resource_type')}")
        print(f"[INPUT] action: {state.get('action')}")

    user_query = state["user_query"].lower().strip()

    # Keyword-based fallback for common queries
    keyword_fallbacks = {
        "list vms": {"intent": "LIST", "resource_type": "VM", "action": "use_coding_agent", "parameters": {}},
        "list vm": {"intent": "LIST", "resource_type": "VM", "action": "use_coding_agent", "parameters": {}},
        "list virtual machines": {"intent": "LIST", "resource_type": "VM", "action": "use_coding_agent", "parameters": {}},
        "list vnets": {"intent": "LIST", "resource_type": "VNET", "action": "use_coding_agent", "parameters": {}},
        "list vnet": {"intent": "LIST", "resource_type": "VNET", "action": "use_coding_agent", "parameters": {}},
        "list virtual networks": {"intent": "LIST", "resource_type": "VNET", "action": "use_coding_agent", "parameters": {}},
        "list storage": {"intent": "LIST", "resource_type": "STORAGE", "action": "use_coding_agent", "parameters": {}},
        "list storage accounts": {"intent": "LIST", "resource_type": "STORAGE", "action": "use_coding_agent", "parameters": {}},
        "list resource groups": {"intent": "LIST", "resource_type": "RESOURCE_GROUP", "action": "use_coding_agent", "parameters": {}},
        "list rgs": {"intent": "LIST", "resource_type": "RESOURCE_GROUP", "action": "use_coding_agent", "parameters": {}},
        "list all": {"intent": "LIST", "resource_type": "ALL", "action": "use_coding_agent", "parameters": {}},
    }

    # Check for exact match
    if user_query in keyword_fallbacks:
        result = keyword_fallbacks[user_query]
        state["intent"] = result["intent"]
        state["resource_type"] = result["resource_type"]
        state["action"] = result["action"]
        state["parameters"] = result["parameters"]

        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] intent: {state['intent']}")
            print(f"[OUTPUT] resource_type: {state['resource_type']}")
            print(f"[OUTPUT] action: {state['action']}")
            print(f"[OUTPUT] parameters: {state['parameters']}")
            print("[NODE: parser_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Use LLM for parsing
    try:
        client, provider, model_name = get_llm_client()
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[LLM] provider={provider}")
        prompt = get_parser_prompt(state["user_query"])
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
            # Clean JSON response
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

            # Force use_coding_agent for list/show/get/display operations
            intent = parsed.get("intent", "").upper()
            if intent in ["LIST", "SHOW", "GET", "DISPLAY", "FIND", "SEARCH"]:
                parsed["action"] = "use_coding_agent"
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(
                        f"[PARSED] forced action to 'use_coding_agent' for intent: {intent}")

            state["intent"] = parsed.get("intent", "LIST")
            state["resource_type"] = parsed.get("resource_type", "ALL")
            state["action"] = parsed.get("action", "use_coding_agent")
            state["parameters"] = parsed.get("parameters", {})
        else:
            raise ValueError("No response from LLM")

    except Exception as e:
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] ERROR: {str(e)}")
        # Fallback to keyword matching
        if "list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query:
            state["intent"] = "LIST"
            state["resource_type"] = "ALL"
            state["action"] = "use_coding_agent"
            state["parameters"] = {}
        else:
            state["intent"] = "LIST"
            state["resource_type"] = "ALL"
            state["action"] = "use_coding_agent"
            state["parameters"] = {}
            state["error"] = f"Parsing error: {str(e)}"

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[OUTPUT] intent: {state.get('intent')}")
        print(f"[OUTPUT] resource_type: {state.get('resource_type')}")
        print(f"[OUTPUT] action: {state.get('action')}")
        print(f"[OUTPUT] parameters: {state.get('parameters')}")
        print("[NODE: parser_node] END")
        print("="*80 + "\n")

    return state

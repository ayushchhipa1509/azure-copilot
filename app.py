"""
Azure Resource Management Chatbot
Streamlit app with LangGraph agent
"""
import streamlit as st
import pandas as pd
import os
import time
from dotenv import load_dotenv
from src.core.agent_graph import run_agent
from src.guardrails.utils import get_guardrail_config_from_selection, get_active_guardrails_list

load_dotenv()

st.set_page_config(page_title="Azure Resource Manager", layout="wide")

st.title("Azure Resource Management Chatbot")

# Guardrail Configuration Sidebar
with st.sidebar:
    st.header("🛡️ Guardrail Configuration")

    # Initialize guardrail mode in session state
    if "guardrail_mode" not in st.session_state:
        st.session_state.guardrail_mode = "All Guardrails"

    # Guardrail selection options
    guardrail_options = [
        "All Guardrails",
        "NeMo Only",
        "Guardrails AI Only",
        "Custom Cloud Only",
        "Hybrid Orchestrator",
        "None (Disabled)"
    ]

    # Get current index
    try:
        current_index = guardrail_options.index(
            st.session_state.guardrail_mode)
    except ValueError:
        current_index = 0

    # Guardrail selection (radio buttons)
    guardrail_mode = st.radio(
        "Testing Mode",
        guardrail_options,
        index=current_index,
        help="Select which guardrails to test. Use individual modes to test one guardrail at a time."
    )

    # Update session state
    st.session_state.guardrail_mode = guardrail_mode

    # Display active guardrails
    st.divider()
    st.subheader("Active Guardrails")

    if guardrail_mode == "All Guardrails":
        st.success("✅ All guardrails enabled")
        st.caption("NeMo + Guardrails AI + Custom Cloud")
    elif guardrail_mode == "NeMo Only":
        st.info("🔵 NeMo Guardrails only")
        st.caption("Prompt injection detection")
    elif guardrail_mode == "Guardrails AI Only":
        st.info("🔵 Guardrails AI only")
        st.caption("PII detection + Cost validation")
    elif guardrail_mode == "Custom Cloud Only":
        st.info("🔵 Custom Cloud Guardrail only")
        st.caption("Resource protection + Code sandbox")
    elif guardrail_mode == "Hybrid Orchestrator":
        st.info("🔵 Hybrid Orchestrator")
        st.caption("Coordinates all guardrails")
    else:
        st.warning("⚠️ All guardrails disabled")
        st.caption("No security checks active")

    st.divider()

    # Debug mode indicator
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        st.success("🔍 Debug Mode: ON")
        st.info("Check terminal/console for detailed node output")
    else:
        st.info(
            "💡 Tip: Set DEBUG_AGENT=true in .env to see detailed debug output")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if isinstance(message["content"], list) and len(message["content"]) > 0:
            # Display as table
            df = pd.DataFrame(message["content"])
            st.dataframe(df, use_container_width=True)
        elif isinstance(message["content"], dict):
            st.json(message["content"])
        else:
            st.write(message["content"])

# Chat input
if prompt := st.chat_input("Ask about Azure resources (e.g., 'list vms', 'show subnets')"):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    # Get agent response
    with st.chat_message("assistant"):
        # Create placeholders for status updates
        status_placeholder = st.empty()
        progress_placeholder = st.empty()

        def update_status(message):
            progress_placeholder.text(message)

        try:
            # Start timing
            start_time = time.time()

            # Show initial processing status
            status_placeholder.info("🤖 Starting agent processing...")
            progress_placeholder.text("🔍 Parsing your request...")

            # Get guardrail config from sidebar selection
            guardrail_config = get_guardrail_config_from_selection(
                st.session_state.guardrail_mode)
            active_guardrails = get_active_guardrails_list(
                st.session_state.guardrail_mode)

            result = run_agent(
                prompt, status_callback=update_status, guardrail_config=guardrail_config)

            # Clear status messages
            status_placeholder.empty()
            progress_placeholder.empty()

            # End timing
            end_time = time.time()
            processing_time = end_time - start_time

            # Display timing info
            st.caption(f"⏱️ Processing time: {processing_time:.2f} seconds")

            # Display guardrail status
            if active_guardrails:
                guardrail_status = " | ".join(active_guardrails)
                st.caption(f"🛡️ Active Guardrails: {guardrail_status}")
            else:
                st.caption("⚠️ Guardrails: Disabled")

            if result.get("error"):
                error_msg = result["error"]
                # Check if error is from guardrail blocking
                if "validation failed" in error_msg.lower() or "blocked" in error_msg.lower():
                    st.error(f"🛡️ Guardrail Blocked: {error_msg}")
                    st.info(
                        "This request was blocked by security guardrails. Try a different query or adjust guardrail settings.")
                else:
                    st.error(f"Error: {error_msg}")
                st.session_state.messages.append(
                    {"role": "assistant", "content": f"Error: {error_msg}"})
            elif result.get("output"):
                output = result["output"]

                if isinstance(output, list) and len(output) > 0:
                    # Display as table
                    df = pd.DataFrame(output)
                    st.dataframe(df, use_container_width=True)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": output})
                elif isinstance(output, dict):
                    st.json(output)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": output})
                else:
                    st.write(output)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": str(output)})

                # Show success message if guardrails were active
                if active_guardrails and not result.get("error"):
                    st.success(
                        f"✅ Request processed successfully with {len(active_guardrails)} guardrail(s) active")
            else:
                st.write("No results returned")
                st.session_state.messages.append(
                    {"role": "assistant", "content": "No results returned"})

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            st.error(error_msg)
            st.session_state.messages.append(
                {"role": "assistant", "content": error_msg})

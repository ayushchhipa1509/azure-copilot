"""
LLM Client Setup
Handles initialization of LLM clients (Hugging Face Router API)
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


def get_llm_client():
    """Get LLM client (Hugging Face Router API with openai/gpt-oss-20b:novita)"""
    hf_token = os.getenv("HF_TOKEN")

    if not OPENAI_AVAILABLE:
        raise ValueError(
            "OpenAI library not installed. Run: pip install openai")

    if not hf_token:
        raise ValueError("No Hugging Face token found. Add HF_TOKEN to .env")

    # Hugging Face Router API configuration
    model_name = "openai/gpt-oss-20b:novita"
    api_base = "https://router.huggingface.co/v1"

    # Create OpenAI client with Hugging Face endpoint
    client = OpenAI(
        api_key=hf_token,
        base_url=api_base
    )

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"[agent-debug] Using Hugging Face Router API")
        print(f"[agent-debug] Model: {model_name}")
        print(f"[agent-debug] API Base: {api_base}")

    return client, "huggingface", model_name


def chat(prompt: str) -> str:
    """Chat function using the configured LLM client"""
    client, _, model_name = get_llm_client()
    r = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return r.choices[0].message.content

# Azure Resource Management Chatbot

A Streamlit-based chatbot application for managing Azure resources using a LangGraph agent with comprehensive guardrails.

## Features

- **Natural Language Interface**: Query Azure resources using plain English
- **LangGraph Agent**: Multi-node agent workflow for parsing, planning, coding, and executing Azure operations
- **Comprehensive Guardrails**: Multi-layer security with NeMo, Guardrails AI, and custom cloud guardrails
- **Azure Resource Management**: List, create, and manage Azure resources (VMs, VNets, Storage Accounts, etc.)

## Project Structure

```
azureStreamlit/
├── app.py                    # Main Streamlit application
├── requirements.txt          # Python dependencies
├── src/                      # Source code
│   ├── core/                 # Core agent infrastructure
│   ├── services/             # External service integrations
│   │   ├── azure/            # Azure resource management
│   │   └── llm/              # LLM client
│   ├── agent/                # Agent nodes and middleware
│   │   ├── nodes/            # Individual agent nodes
│   │   └── middleware/       # Agent middleware
│   ├── guardrails/           # Guardrails system
│   └── prompts/              # Prompt templates
├── config/                   # Configuration files
│   └── nemo/                 # NeMo guardrail configs
├── docs/                     # Documentation
│   └── guardrails/           # Guardrails documentation
└── tests/                    # Test files
```

## Setup

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables**
   Create a `.env` file in the root directory:
   ```env
   # Azure Credentials
   AZURE_TENANT_ID=your_tenant_id
   AZURE_CLIENT_ID=your_client_id
   AZURE_CLIENT_SECRET=your_client_secret
   AZURE_SUBSCRIPTION_ID=your_subscription_id
   
   # LLM Configuration
   HF_TOKEN=your_huggingface_token
   
   # Optional: Debug Mode
   DEBUG_AGENT=false
   ```

3. **Run the Application**
   ```bash
   streamlit run app.py
   ```

## Usage

The chatbot supports various Azure resource queries:

- **List Resources**: "list vms", "show storage accounts", "get subnets"
- **Create Resources**: "create a storage account named mystorage", "create a blob container named mybucket"
- **Query Specific Resources**: "show NSG rules for port 80", "list load balancers"

## Guardrails

The application includes multiple guardrail layers for security:

- **NeMo Guardrails**: Prompt injection detection
- **Guardrails AI**: PII detection and cost validation
- **Custom Cloud Guardrails**: Resource protection and code sandboxing

See [docs/guardrails/README.md](docs/guardrails/README.md) for detailed information.

## Documentation

- [Guardrails Documentation](docs/guardrails/README.md)
- [Guardrails Strategy](docs/guardrails/strategy.md)
- [Agent Integration Guide](docs/guardrails/agent_integration.md)
- [Example Queries](docs/examples.md)

## Development

The project follows a modular structure:

- **Core**: Agent graph and state management
- **Services**: External integrations (Azure, LLM)
- **Agent**: Node implementations and middleware
- **Guardrails**: Security and validation layers

## License

[Add your license here]

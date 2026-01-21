# Azure Streamlit Agent Documentation

This directory contains comprehensive documentation for the Azure Resource Management Chatbot.

## Documentation Index

### Guardrails Documentation

- **[README.md](guardrails/README.md)**: Guardrails implementation guide and overview
- **[strategy.md](guardrails/strategy.md)**: Comprehensive guardrails strategy and architecture
- **[agent_integration.md](guardrails/agent_integration.md)**: How guardrails integrate with the agent workflow

### Examples

- **[examples.md](examples.md)**: Example queries and usage patterns

## Quick Start

1. Read the main [README.md](../README.md) for setup instructions
2. Review [guardrails/README.md](guardrails/README.md) to understand the security system
3. Check [examples.md](examples.md) for query examples

## Architecture Overview

The application uses a LangGraph-based agent with the following workflow:

1. **Parser Node**: Extracts intent and parameters from user queries
2. **Planner Node**: Generates execution plans
3. **Coding Node**: Generates Python code for Azure operations
4. **Executor Node**: Safely executes the generated code
5. **Presenter Node**: Formats results for display

Guardrails are integrated at multiple points:
- Input validation (before parser)
- Intent validation (after parser)
- Code validation (after coding)
- Result validation (after execution)

## Contributing

When adding new features:

1. Follow the modular structure in `src/`
2. Add appropriate guardrails for new operations
3. Update documentation as needed
4. Add tests in the `tests/` directory

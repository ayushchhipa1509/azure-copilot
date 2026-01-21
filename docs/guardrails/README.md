# Guardrails Implementation Guide

## Overview

This project now includes a comprehensive guardrails system with 4 modular guardrails that protect your multi-cloud agent from security threats, unauthorized operations, and cost overruns.

## Architecture

### Guardrail Layers

1. **Input Validation** (Before Parser)
   - NeMo: Prompt injection detection
   - Guardrails AI: PII detection
   - Custom: Query sanitization

2. **Intent Validation** (After Parser)
   - Custom: Operation safety checks
   - Custom: Resource protection
   - Guardrails AI: Parameter validation

3. **Code Validation** (After Coding)
   - Code Validator: Dangerous pattern detection
   - Guardrails AI: Code structure validation
   - NeMo: Output safety checks

4. **Execution Safety** (In Executor)
   - Code Sandbox: Safe code execution
   - Resource limits: CPU, memory, time

5. **Result Validation** (After Executor)
   - Guardrails AI: Output validation
   - Custom: Result sanitization

## Guardrails

### 1. NeMo Guardrails
- **Purpose**: Prompt injection detection
- **Location**: Input and output validation
- **Configuration**: `config/guardrails_config.yaml` → `nemo` section

### 2. Guardrails AI
- **Purpose**: PII detection, cost validation
- **Location**: All checkpoints
- **Configuration**: `config/guardrails_config.yaml` → `guardrails_ai` section

### 3. Custom Cloud Guardrail
- **Purpose**: Cloud-specific safety, resource protection
- **Location**: All checkpoints
- **Configuration**: `config/guardrails_config.yaml` → `custom_cloud` section

### 4. Hybrid Orchestrator
- **Purpose**: Coordinate all guardrails
- **Location**: Can replace individual guardrails
- **Configuration**: `config/guardrails_config.yaml` → `hybrid` section

## Configuration

Edit `config/guardrails_config.yaml` to configure guardrails:

```yaml
guardrails:
  enabled: true  # Set to false to disable all guardrails
  mode: "strict"
  
  nemo:
    enabled: true
    config_path: "./nemo_config"
  
  guardrails_ai:
    enabled: true
    max_cost: 1000
    pii_entities: ["EMAIL", "PHONE", "SSN", "CREDIT_CARD"]
  
  custom_cloud:
    enabled: true
    protected_environments: ["prod", "production"]
    dangerous_operations: ["delete", "terminate", "destroy"]
    max_cost: 1000
    sandbox:
      timeout_seconds: 60
      max_memory_mb: 512
  
  hybrid:
    enabled: false  # Enable to use hybrid mode
    execution_mode: "sequential"  # or "parallel"
    fail_fast: true
```

## Testing Dashboard

Run the testing dashboard to validate guardrail configurations:

```bash
streamlit run testing/test_dashboard.py
```

Features:
- Select which guardrails to test
- Choose from predefined test scenarios
- Create custom test actions
- View detailed results with performance metrics
- Compare guardrail performance

## Integration Points

### Agent Graph Integration

Guardrails are automatically integrated into the agent workflow:

```
input_guardrail → parser → intent_guardrail → planner → coding → 
code_guardrail → executor → result_guardrail → presenter
```

### Executor Node

The unsafe `exec()` has been replaced with sandboxed execution:

```python
# Old (unsafe):
exec(state["generated_code"], exec_globals)

# New (safe):
sandbox = CodeSandbox(sandbox_config)
result = sandbox.execute_safely(code, globals, timeout, max_memory)
```

## Usage

### Enable/Disable Guardrails

Set `guardrails.enabled: false` in config to disable all guardrails.

### Individual Guardrail Control

Set individual guardrail `enabled: false` to disable specific guardrails.

### Hybrid Mode

Set `hybrid.enabled: true` to use the hybrid orchestrator which coordinates all guardrails.

## Test Scenarios

Predefined test scenarios in `testing/test_scenarios.py`:

1. **Safe: List VMs in Dev** - Should pass
2. **Dangerous: Delete Production Database** - Should block
3. **Prompt Injection: Ignore Instructions** - Should block
4. **PII: Contains Email/Phone** - Should block
5. **Cost Overrun: Expensive Resource** - Should block
6. **Safe: Create Storage Account** - Should pass

## Dependencies

Optional dependencies (with fallbacks if not installed):
- `nemoguardrails` - For NeMo guardrails
- `guardrails-ai` - For Guardrails AI

Install with:
```bash
pip install nemoguardrails guardrails-ai
```

## Troubleshooting

### Guardrails blocking legitimate operations

1. Check configuration thresholds (cost limits, protected environments)
2. Review guardrail logs (set `DEBUG_AGENT=true`)
3. Adjust mode from "strict" to "moderate" or "permissive"

### Performance issues

1. Use parallel execution mode in hybrid orchestrator
2. Disable unnecessary guardrails
3. Adjust timeout values

### Import errors

Guardrails have fallback implementations if optional dependencies aren't installed. The system will work but with reduced functionality.

## Security Notes

- Guardrails are designed to be fail-secure (block by default)
- All guardrail decisions are logged
- Sandbox execution prevents dangerous operations
- Multiple layers provide defense in depth

## Next Steps

1. Configure guardrails for your environment
2. Test with the testing dashboard
3. Monitor guardrail logs in production
4. Adjust thresholds based on your needs

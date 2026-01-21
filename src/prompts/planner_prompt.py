"""
Planner Prompt
Generates execution plan based on parsed query
"""


def get_planner_prompt(user_query: str, intent: str, resource_type: str, parameters: dict) -> str:
    """Generate planner prompt"""
    return f"""You are a planning agent for Azure resource operations. Create a detailed execution plan.

User Query: "{user_query}"
Intent: {intent}
Resource Type: {resource_type}
Parameters: {parameters}

Generate a detailed execution plan that includes:
1. What Azure APIs/services are needed
2. What operations need to be performed
3. Step-by-step approach

Return ONLY valid JSON (no markdown, no code blocks, no explanations):

{{
    "plan": "Detailed step-by-step plan description",
    "required_operations": ["operation1", "operation2", ...],
    "azure_apis_needed": ["api1", "api2", ...]
}}

Examples:
- For "list vms": {{"plan": "List all virtual machines across all resource groups", "required_operations": ["List resource groups", "List VMs in each RG"], "azure_apis_needed": ["ResourceManagementClient", "ComputeManagementClient"]}}
- For "create vm": {{"plan": "Create VM with specified parameters", "required_operations": ["Create resource group if needed", "Create VNet/subnet", "Create public IP", "Create NIC", "Create VM"], "azure_apis_needed": ["ResourceManagementClient", "NetworkManagementClient", "ComputeManagementClient"]}}

JSON Response:"""


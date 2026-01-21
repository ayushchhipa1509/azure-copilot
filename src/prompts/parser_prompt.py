"""
Parser Prompt
Extracts intent, resource type, and action from user query
"""


def get_parser_prompt(user_query: str) -> str:
    """Generate parser prompt"""
    return f"""You are a query parser for an Azure resource management chatbot. Extract structured information from the user's natural language query.

User Query: "{user_query}"

Extract the following information and return ONLY valid JSON (no markdown, no code blocks, no explanations):

{{
    "intent": "LIST|CREATE|SHOW|GET|DISPLAY|FIND|SEARCH",
    "resource_type": "VM|VNET|SUBNET|NSG|NSG_RULE|STORAGE|BUCKET|CONTAINER|RESOURCE_GROUP|LOAD_BALANCER|ALL",
    "action": "use_coding_agent",
    "parameters": {{}}
}}

Rules:
1. For LIST/SHOW/GET/DISPLAY/FIND/SEARCH queries, set "action": "use_coding_agent"
2. For CREATE queries, set "action": "use_coding_agent"
3. Extract any parameters (names, locations, sizes, etc.) into the "parameters" object
4. If resource type is unclear, use "ALL"
5. Return ONLY the JSON object, nothing else

Examples:
- "list vms" -> {{"intent": "LIST", "resource_type": "VM", "action": "use_coding_agent", "parameters": {{}}}}
- "show network security groups" -> {{"intent": "SHOW", "resource_type": "NSG", "action": "use_coding_agent", "parameters": {{}}}}
- "create a vm named test-vm in eastus" -> {{"intent": "CREATE", "resource_type": "VM", "action": "use_coding_agent", "parameters": {{"name": "test-vm", "location": "eastus"}}}}
- "find NSG rules allowing 0.0.0.0/0" -> {{"intent": "FIND", "resource_type": "NSG_RULE", "action": "use_coding_agent", "parameters": {{"source_address": "0.0.0.0/0"}}}}
- "find inbound NSG rules" -> {{"intent": "FIND", "resource_type": "NSG_RULE", "action": "use_coding_agent", "parameters": {{"direction": "Inbound"}}}}
- "find NSG rules with port 80 allowed" -> {{"intent": "FIND", "resource_type": "NSG_RULE", "action": "use_coding_agent", "parameters": {{"port": 80, "access": "Allow"}}}}
- "find security groups where 0.0.0.0 is allowed on port 80" -> {{"intent": "FIND", "resource_type": "NSG_RULE", "action": "use_coding_agent", "parameters": {{"source_address": "0.0.0.0/0", "port": 80, "access": "Allow"}}}}
- "find outbound rules allowing port 443" -> {{"intent": "FIND", "resource_type": "NSG_RULE", "action": "use_coding_agent", "parameters": {{"direction": "Outbound", "port": 443, "access": "Allow"}}}}
- "create vnet with private and public subnets with nat gateway" -> {{"intent": "CREATE", "resource_type": "VNET", "action": "use_coding_agent", "parameters": {{"create_nat_gateway": true, "create_nsg_rules": true}}}}
- "create virtual network with subnets, nat gateway, nsg rules and route tables" -> {{"intent": "CREATE", "resource_type": "VNET", "action": "use_coding_agent", "parameters": {{"create_nat_gateway": true, "create_nsg_rules": true, "create_route_table": true}}}}
- "list buckets" -> {{"intent": "LIST", "resource_type": "BUCKET", "action": "use_coding_agent", "parameters": {{}}}}
- "list blob containers" -> {{"intent": "LIST", "resource_type": "CONTAINER", "action": "use_coding_agent", "parameters": {{}}}}
- "create bucket named my-bucket in storage account mystorage" -> {{"intent": "CREATE", "resource_type": "BUCKET", "action": "use_coding_agent", "parameters": {{"name": "my-bucket", "storage_account": "mystorage"}}}}
- "create storage account named mystorage" -> {{"intent": "CREATE", "resource_type": "STORAGE", "action": "use_coding_agent", "parameters": {{"name": "mystorage", "location": "eastus"}}}}
- "create storage account in eastus" -> {{"intent": "CREATE", "resource_type": "STORAGE", "action": "use_coding_agent", "parameters": {{"location": "eastus"}}}}

JSON Response:"""


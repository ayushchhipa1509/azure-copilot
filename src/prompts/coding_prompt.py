"""
Coding Prompt
Generates Python code to execute Azure operations
"""


def get_coding_prompt(user_query: str, plan: str, required_operations: list, azure_apis_needed: list) -> str:
    """Generate coding prompt"""
    return f"""You are a code generation agent for Azure operations. Generate Python code to execute the plan.

User Query: "{user_query}"
Plan: {plan}
Required Operations: {required_operations}
Azure APIs Needed: {azure_apis_needed}

Generate Python code that:
1. ALWAYS uses fetch functions from src.services.azure.resources for LIST operations (fetch_virtual_machines, fetch_virtual_networks, etc.)
2. NEVER directly uses Azure SDK clients for listing - always use the fetch functions
3. Returns a list of dictionaries (for list operations) or a status dict (for create operations)
4. Handles errors gracefully

CRITICAL RULE: For LIST/SHOW/GET operations, ALWAYS use fetch functions from src.services.azure.resources. Do NOT create SDK clients and iterate manually.

Code structure:
```python
def execute_operation(credential, subscription_id):
    try:
        # Import Azure SDK clients
        from azure.mgmt.resource import ResourceManagementClient
        from azure.mgmt.compute import ComputeManagementClient
        from azure.mgmt.network import NetworkManagementClient
        from azure.mgmt.storage import StorageManagementClient
        from src.services.azure.resources import (
            get_azure_credentials, get_subscription_id,
            fetch_virtual_machines, fetch_virtual_networks, fetch_subnets,
            fetch_network_security_groups, fetch_nsg_rules, fetch_storage_accounts,
            fetch_resource_groups, fetch_load_balancers,
            fetch_blob_containers,
            create_virtual_machine, create_load_balancer,
            create_virtual_network_with_subnets, create_blob_container,
            create_storage_account
        )
        
        # Access parameters safely (if needed for CREATE operations)
        # parameters and user_query are available in the execution environment
        # Use: parameters.get('key', default_value) to avoid KeyError
        
        # Your code here
        # Return list of dicts for list operations
        # Return dict with status for create operations
        
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {{str(e)}}")
```

CRITICAL RULES:

1. ALWAYS USE FETCH FUNCTIONS FOR LISTING:
   - For listing VMs: use fetch_virtual_machines(credential, subscription_id)
   - For listing VNets: use fetch_virtual_networks(credential, subscription_id)
   - For listing subnets: use fetch_subnets(credential, subscription_id)
   - For listing NSGs: use fetch_network_security_groups(credential, subscription_id)
   - For listing NSG rules: use fetch_nsg_rules(credential, subscription_id, source_address=None, direction=None, port=None, access=None)
     * Filter by source address: fetch_nsg_rules(credential, subscription_id, source_address="0.0.0.0/0")
     * Filter by direction: fetch_nsg_rules(credential, subscription_id, direction="Inbound") or direction="Outbound"
     * Filter by port: fetch_nsg_rules(credential, subscription_id, port=80) or port=443
     * Filter by access: fetch_nsg_rules(credential, subscription_id, access="Allow") or access="Deny"
     * Combine filters: fetch_nsg_rules(credential, subscription_id, source_address="0.0.0.0/0", direction="Inbound", port=80)
   - For listing storage: use fetch_storage_accounts(credential, subscription_id)
   - For listing resource groups: use fetch_resource_groups(credential, subscription_id)
   - For listing load balancers: use fetch_load_balancers(credential, subscription_id)
   - For listing blob containers (buckets): use fetch_blob_containers(credential, subscription_id)
   
2. NEVER USE SDK CLIENTS DIRECTLY FOR LISTING:
   - DO NOT create NetworkManagementClient and call virtual_networks.list()
   - DO NOT create ComputeManagementClient and call virtual_machines.list()
   - ALWAYS use the fetch functions instead - they handle everything and return dicts

3. FETCH FUNCTIONS RETURN DICTIONARIES:
   - All fetch functions return lists of DICTIONARIES, not Azure SDK objects
   - Dictionary keys are capitalized: "Name", "ResourceGroup", "Location", "ID", etc.
   - Use dictionary access: item['Name'] or item.get('Name')
   - NEVER use dot notation (.name) on results from fetch functions

4. CORRECT PATTERN (ALWAYS USE THIS):
```python
# For listing - ALWAYS use fetch functions
results = fetch_virtual_networks(credential, subscription_id)
# results is a list of dicts, each dict has keys like 'Name', 'ResourceGroup', etc.
# You can return results directly, or filter/transform if needed
return results
```

5. WRONG PATTERN (NEVER DO THIS):
```python
# DO NOT create SDK clients for listing
network_client = NetworkManagementClient(credential, subscription_id)
for rg in resource_client.resource_groups.list():
    for vnet in network_client.virtual_networks.list(rg.name):
        # This is WRONG - don't do this for listing
        # Use fetch_virtual_networks() instead!
```

6. FOR CREATE OPERATIONS:
   - Use create functions from azure_resources when available
   - Return dict with "status": "success" or "error"
   - For creating storage accounts: use create_storage_account(credential, subscription_id, resource_group, storage_account_name, location, sku="Standard_LRS", kind="StorageV2")
     * Example: create_storage_account(credential, subscription_id, "my-rg", "mystorageaccount", "eastus")
     * CRITICAL: Storage account names must be:
       - Globally unique across all Azure
       - 3-24 characters in length
       - Lowercase letters and numbers ONLY (no uppercase, no hyphens, no underscores)
       - The function automatically normalizes names to lowercase and removes invalid characters
     * If user provides "myStorage", it will be normalized to "mystorage"
   - For creating blob containers (buckets): use create_blob_container(credential, subscription_id, storage_account_name, container_name, resource_group=None, public_access="None")
     * Example: create_blob_container(credential, subscription_id, "mystorageaccount", "my-bucket", resource_group="my-rg", public_access="None")
     * Note: In Azure, "buckets" are called "blob containers"
     * CRITICAL: 
       - Storage account must EXIST before creating containers
       - If query says "create blob container named X in storage account Y", use create_blob_container with storage_account_name=Y and container_name=X
       - DO NOT call create_storage_account when the user wants to create a blob container
       - The storage_account_name parameter is the EXISTING storage account where the container will be created

7. NSG RULES FILTERING:
   - The fetch_nsg_rules function supports advanced filtering:
   - Filter by source address: fetch_nsg_rules(credential, subscription_id, source_address="0.0.0.0/0")
   - Filter by direction: fetch_nsg_rules(credential, subscription_id, direction="Inbound") or direction="Outbound"
   - Filter by port: fetch_nsg_rules(credential, subscription_id, port=80) or port=443
   - Filter by access: fetch_nsg_rules(credential, subscription_id, access="Allow") or access="Deny"
   - Combine multiple filters: fetch_nsg_rules(credential, subscription_id, source_address="0.0.0.0/0", direction="Inbound", port=80, access="Allow")
   - Example queries:
     * "find NSG rules allowing 0.0.0.0/0" -> fetch_nsg_rules(credential, subscription_id, source_address="0.0.0.0/0", access="Allow")
     * "find inbound rules with port 80" -> fetch_nsg_rules(credential, subscription_id, direction="Inbound", port=80)
     * "find security groups where 0.0.0.0 is allowed on port 80" -> fetch_nsg_rules(credential, subscription_id, source_address="0.0.0.0/0", port=80, access="Allow")
   
8. VNET CREATION WITH ADVANCED FEATURES:
   - For creating VNets with multiple subnets, NAT Gateway, NSG rules, and route tables:
   - Use: create_virtual_network_with_subnets(
       credential, subscription_id, resource_group, vnet_name, location,
       address_space="10.0.0.0/16",
       subnets=[
           dict(name="public-subnet", address_prefix="10.0.1.0/24", type="public"),
           dict(name="private-subnet", address_prefix="10.0.2.0/24", type="private")
       ],
       create_nat_gateway=True,  # Creates NAT Gateway for private subnets
       create_nsg_rules=True,    # Creates NSG with basic rules (SSH, HTTP, HTTPS)
       create_route_table=True   # Creates route tables for subnets
   )
   - Example for creating VNet with private/public subnets and NAT Gateway:
   ```python
   subnet_list = [
       dict(name="public-subnet", address_prefix="10.0.1.0/24", type="public"),
       dict(name="private-subnet", address_prefix="10.0.2.0/24", type="private")
   ]
   result = create_virtual_network_with_subnets(
       credential, subscription_id,
       parameters.get('resource_group', 'my-rg'),
       parameters.get('vnet_name', 'my-vnet'),
       parameters.get('location', 'eastus'),
       address_space=parameters.get('address_space', '10.0.0.0/16'),
       subnets=subnet_list,
       create_nat_gateway=True,
       create_nsg_rules=True,
       create_route_table=True
   )
   return result
   ```

Generate ONLY the Python function code (the execute_operation function), no markdown, no explanations, no code blocks."""


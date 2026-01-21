"""
Coding Node
Generates Python code to execute Azure operations
"""
import os
import re
import random
import string
from src.core.agent_state import AgentState
from src.services.llm.client import get_llm_client
from src.prompts.coding_prompt import get_coding_prompt


def coding_node(state: AgentState) -> AgentState:
    """Generate Python code for execution"""
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print("="*80)
        print("[NODE: coding_node] START")
        print(f"[INPUT] user_query: {state.get('user_query')}")
        print(f"[INPUT] plan: {state.get('plan', '')[:100]}...")
        print(
            f"[INPUT] required_operations: {state.get('required_operations', [])}")
        print(
            f"[INPUT] azure_apis_needed: {state.get('azure_apis_needed', [])}")

    # Update status if callback available
    if state.get("_status_callback"):
        state["_status_callback"]("💻 Generating code...")

    user_query = state["user_query"].lower()

    # Fallback for VM listing
    if ("vm" in user_query or "virtual machine" in user_query) and ("list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query):
        fallback_code = """def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import fetch_virtual_machines
        results = fetch_virtual_machines(credential, subscription_id)
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {str(e)}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = "Using fallback code for listing VMs"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for VM listing (forced)")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for subnet listing
    if ("subnet" in user_query) and ("list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query):
        fallback_code = """def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import fetch_subnets
        results = fetch_subnets(credential, subscription_id)
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {str(e)}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = "Using fallback code for listing subnets"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for Subnet listing (forced)")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for NSG listing
    if ("network security group" in user_query or "nsg" in user_query) and ("list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query) and "rule" not in user_query:
        fallback_code = """def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import fetch_network_security_groups
        results = fetch_network_security_groups(credential, subscription_id)
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {str(e)}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = "Using fallback code for listing NSGs"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for NSG listing (forced)")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for NSG rules with advanced filtering
    if ("nsg rule" in user_query or "network security group rule" in user_query) or (("nsg" in user_query or "network security group" in user_query) and "rule" in user_query):
        source_address = None
        direction = None
        port = None
        access = None
        
        # Extract source address
        if "0.0.0.0/0" in user_query:
            source_address = "0.0.0.0/0"
        elif "0.0.0.0" in user_query:
            source_address = "0.0.0.0"
        
        # Extract direction
        if "inbound" in user_query.lower():
            direction = "Inbound"
        elif "outbound" in user_query.lower():
            direction = "Outbound"
        
        # Extract port (look for common ports or explicit port numbers)
        port_match = re.search(r'\b(port\s+)?(\d{2,5})\b', user_query.lower())
        if port_match:
            try:
                port = int(port_match.group(2))
            except ValueError:
                pass
        
        # Common port names
        if "port 80" in user_query.lower() or "http" in user_query.lower():
            port = 80
        elif "port 443" in user_query.lower() or "https" in user_query.lower():
            port = 443
        elif "port 22" in user_query.lower() or "ssh" in user_query.lower():
            port = 22
        
        # Extract access type
        if "allow" in user_query.lower() and "deny" not in user_query.lower():
            access = "Allow"
        elif "deny" in user_query.lower():
            access = "Deny"

        fallback_code = f"""def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import fetch_nsg_rules
        source_addr = {repr(source_address)}
        direction_filter = {repr(direction)}
        port_filter = {repr(port)}
        access_filter = {repr(access)}
        results = fetch_nsg_rules(
            credential, 
            subscription_id, 
            source_address=source_addr,
            direction=direction_filter,
            port=port_filter,
            access=access_filter
        )
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {{str(e)}}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = f"Using fallback code for listing NSG rules (filters: source={source_address}, direction={direction}, port={port}, access={access})"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for NSG rules (forced)")
            print(f"[OUTPUT] Filters: source={source_address}, direction={direction}, port={port}, access={access}")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for Storage Account listing
    if ("storage account" in user_query or "storageaccount" in user_query) and ("list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query) and "container" not in user_query and "bucket" not in user_query:
        fallback_code = """def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import fetch_storage_accounts
        results = fetch_storage_accounts(credential, subscription_id)
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {str(e)}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = "Using fallback code for listing storage accounts"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for Storage Account listing (forced)")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for Load Balancer listing
    if ("load balancer" in user_query or "lb" in user_query) and ("list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query):
        fallback_code = """def execute_operation(credential, subscription_id):
    try:
        from azure.mgmt.network import NetworkManagementClient
        from azure.mgmt.resource import ResourceManagementClient
        from src.services.azure.resources import fetch_load_balancers
        results = fetch_load_balancers(credential, subscription_id)
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {str(e)}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = "Using fallback code for listing load balancers"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for Load Balancer listing (forced)")
            print(f"[OUTPUT] generated_code length: {len(fallback_code)}")
            print(f"[OUTPUT] error: {state.get('error')}")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for bucket/container listing
    if ("bucket" in user_query or "container" in user_query or "blob container" in user_query) and ("list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query):
        fallback_code = """def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import fetch_blob_containers
        results = fetch_blob_containers(credential, subscription_id)
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {str(e)}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = "Using fallback code for listing blob containers (buckets)"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for bucket/container listing (forced)")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for bucket/container creation (check BEFORE storage account creation)
    if ("create" in user_query or "make" in user_query) and ("bucket" in user_query or ("container" in user_query and "blob" in user_query)):
        # Extract parameters
        container_name = state.get("parameters", {}).get("name") or state.get("parameters", {}).get("container_name") or state.get("parameters", {}).get("bucket_name")
        storage_account = state.get("parameters", {}).get("storage_account") or state.get("parameters", {}).get("storage_account_name")
        resource_group = state.get("parameters", {}).get("resource_group")
        public_access = state.get("parameters", {}).get("public_access", "None")
        
        # Try to extract from query if not in parameters
        if not container_name:
            # Look for "bucket named X" or "container named X" or "blob container named X"
            name_match = re.search(r'(?:bucket|blob\s+container|container)\s+(?:named\s+)?([a-z0-9-]+)', user_query.lower())
            if name_match:
                container_name = name_match.group(1)
        
        # Extract storage account name from query
        if not storage_account:
            # Look for patterns like "in the storage account X" or "in storage account X"
            storage_match = re.search(r'in\s+(?:the\s+)?storage\s+account\s+([a-z0-9]+)', user_query.lower())
            if storage_match:
                storage_account = storage_match.group(1)
            else:
                # Try alternative pattern: "storage account X"
                storage_match2 = re.search(r'storage\s+account\s+([a-z0-9]+)', user_query.lower())
                if storage_match2:
                    storage_account = storage_match2.group(1)
        
        if not container_name:
            container_name = "my-bucket"
        if not storage_account:
            storage_account = "mystorageaccount"

        fallback_code = f"""def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import create_blob_container
        result = create_blob_container(
            credential,
            subscription_id,
            "{storage_account}",
            "{container_name}",
            resource_group={repr(resource_group)},
            public_access="{public_access}"
        )
        return result
    except Exception as e:
        raise Exception(f"Error executing operation: {{str(e)}}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = f"Using fallback code for creating blob container (bucket) '{container_name}'"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for bucket/container creation")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for storage account creation (check AFTER blob container creation)
    if ("create" in user_query or "make" in user_query) and ("storage account" in user_query or "storageaccount" in user_query) and "blob container" not in user_query and "bucket" not in user_query:
        # Extract parameters
        storage_account_name = state.get("parameters", {}).get("name") or state.get("parameters", {}).get("storage_account_name")
        resource_group = state.get("parameters", {}).get("resource_group")
        location = state.get("parameters", {}).get("location", "eastus")
        sku = state.get("parameters", {}).get("sku", "Standard_LRS")
        
        # Try to extract from query if not in parameters
        if not storage_account_name:
            # Look for "storage account named X" or "storage account X" (case-insensitive)
            name_match = re.search(r'storage\s+account\s+(?:named\s+)?([a-z0-9]{3,24})', user_query.lower())
            if name_match:
                storage_account_name = name_match.group(1)
            else:
                # Try to find any word that might be the storage account name
                # Look for patterns like "myStorage", "mystorage", etc.
                words = re.findall(r'\b([a-zA-Z0-9]{3,24})\b', user_query)
                for word in words:
                    if word.lower() not in ['create', 'storage', 'account', 'named', 'in', 'the', 'a', 'an']:
                        storage_account_name = word.lower()  # Normalize to lowercase
                        break
        
        # Normalize storage account name: lowercase, alphanumeric only
        if storage_account_name:
            storage_account_name = ''.join(c for c in storage_account_name.lower() if c.isalnum())
            if len(storage_account_name) < 3:
                storage_account_name = None  # Reset if too short after normalization
        
        if not storage_account_name:
            # Generate a default name (Azure requires 3-24 chars, lowercase alphanumeric)
            storage_account_name = "mystorage" + ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
        
        if not resource_group:
            resource_group = "my-rg"

        fallback_code = f"""def execute_operation(credential, subscription_id):
    try:
        from azure_resources import create_storage_account
        result = create_storage_account(
            credential,
            subscription_id,
            "{resource_group}",
            "{storage_account_name}",
            "{location}",
            sku="{sku}"
        )
        return result
    except Exception as e:
        raise Exception(f"Error executing operation: {{str(e)}}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = f"Using fallback code for creating storage account '{storage_account_name}'"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for storage account creation")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for bucket/container listing
    if ("bucket" in user_query or "container" in user_query or "blob container" in user_query) and ("list" in user_query or "show" in user_query or "get" in user_query or "display" in user_query):
        fallback_code = """def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import fetch_blob_containers
        results = fetch_blob_containers(credential, subscription_id)
        return results
    except Exception as e:
        raise Exception(f"Error executing operation: {str(e)}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = "Using fallback code for listing blob containers (buckets)"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for bucket/container listing (forced)")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for bucket/container creation
    if ("create" in user_query or "make" in user_query) and ("bucket" in user_query or ("container" in user_query and "blob" in user_query)):
        # Extract parameters
        container_name = state.get("parameters", {}).get("name") or state.get("parameters", {}).get("container_name") or state.get("parameters", {}).get("bucket_name")
        storage_account = state.get("parameters", {}).get("storage_account") or state.get("parameters", {}).get("storage_account_name")
        resource_group = state.get("parameters", {}).get("resource_group")
        public_access = state.get("parameters", {}).get("public_access", "None")
        
        # Try to extract from query if not in parameters
        if not container_name:
            # Look for "bucket named X" or "container named X" or "blob container named X"
            name_match = re.search(r'(?:bucket|blob\s+container|container)\s+(?:named\s+)?([a-z0-9-]+)', user_query.lower())
            if name_match:
                container_name = name_match.group(1)
        
        # Extract storage account name from query
        if not storage_account:
            # Look for patterns like "in the storage account X" or "in storage account X"
            storage_match = re.search(r'in\s+(?:the\s+)?storage\s+account\s+([a-z0-9]+)', user_query.lower())
            if storage_match:
                storage_account = storage_match.group(1)
            else:
                # Try alternative pattern: "storage account X"
                storage_match2 = re.search(r'storage\s+account\s+([a-z0-9]+)', user_query.lower())
                if storage_match2:
                    storage_account = storage_match2.group(1)
        
        if not container_name:
            container_name = "my-bucket"
        if not storage_account:
            storage_account = "mystorageaccount"

        fallback_code = f"""def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import create_blob_container
        result = create_blob_container(
            credential,
            subscription_id,
            "{storage_account}",
            "{container_name}",
            resource_group={repr(resource_group)},
            public_access="{public_access}"
        )
        return result
    except Exception as e:
        raise Exception(f"Error executing operation: {{str(e)}}")"""
        state["generated_code"] = fallback_code
        state["code_explanation"] = f"Using fallback code for creating blob container (bucket) '{container_name}'"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for bucket/container creation")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Fallback for VM creation in existing VNet
    if ("create" in user_query or "make" in user_query) and ("vm" in user_query or "virtual machine" in user_query) and ("vnet" in user_query or "virtual network" in user_query):
        # Extract VNet name from parameters or query
        vnet_name = state.get("parameters", {}).get("vnet_name", "myVNet")
        if "myVNet" in user_query:
            vnet_name = "myVNet"

        fallback_code = f'''def execute_operation(credential, subscription_id):
    try:
        from src.services.azure.resources import create_virtual_machine_in_vnet
        import uuid
        
        # Use parameters from state or defaults
        vm_name = "{state.get('parameters', {}).get('name', 'default-vm')}"
        vnet_name = "{vnet_name}"
        location = "eastus"  # Default location
        vm_size = "Standard_B1s"
        
        result = create_virtual_machine_in_vnet(
            credential,
            subscription_id,
            "default-rg",  # Default resource group
            vm_name,
            vnet_name,
            location,
            vm_size
        )
        return result
    except Exception as e:
        raise Exception(f"Error creating VM: {{str(e)}}")'''

        state["generated_code"] = fallback_code
        state["code_explanation"] = f"Using fallback code for VM creation in VNet '{vnet_name}'"
        state["error"] = None
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] Using FALLBACK code for VM creation in VNet")
            print("[NODE: coding_node] END (fallback)")
            print("="*80 + "\n")
        return state

    # Use LLM for code generation
    try:
        client, provider, model_name = get_llm_client()
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[LLM] provider={provider}")
        prompt = get_coding_prompt(
            state["user_query"],
            state.get("plan", ""),
            state.get("required_operations", []),
            state.get("azure_apis_needed", [])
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
                print(f"[LLM] response preview: {result_text[:500]}...")

        if result_text:
            # Extract code from markdown if present
            code_match = re.search(
                r'```(?:python)?\s*(.*?)```', result_text, re.DOTALL)
            if code_match:
                result_text = code_match.group(1).strip()
            else:
                result_text = result_text.strip()

            # Ensure it's a function definition
            if not result_text.startswith("def execute_operation"):
                # Try to find the function
                func_match = re.search(
                    r'def execute_operation.*', result_text, re.DOTALL)
                if func_match:
                    result_text = func_match.group(0)
                else:
                    # Wrap in function if needed
                    result_text = f"def execute_operation(credential, subscription_id):\n    try:\n        {result_text}\n    except Exception as e:\n        raise Exception(f'Error executing operation: {{str(e)}}')"

            # Post-process: Validate code follows best practices (no automatic fixing - rely on LLM)
            # Check if code is using SDK clients directly instead of fetch functions
            uses_sdk_directly = any(
                pattern in result_text for pattern in [
                    'NetworkManagementClient', 'ComputeManagementClient',
                    'StorageManagementClient', 'virtual_networks.list',
                    'virtual_machines.list', 'storage_accounts.list',
                    'load_balancers.list', 'network_security_groups.list'
                ]
            )

            uses_fetch_functions = any(
                func in result_text for func in [
                    'fetch_virtual_machines', 'fetch_virtual_networks', 'fetch_subnets',
                    'fetch_network_security_groups', 'fetch_nsg_rules', 'fetch_storage_accounts',
                    'fetch_resource_groups', 'fetch_load_balancers'
                ]
            )

            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                if uses_sdk_directly and not uses_fetch_functions:
                    print(
                        f"[CODE] WARNING: Code uses SDK clients directly - should use fetch functions instead!")
                    print(
                        f"[CODE] WARNING: SDK objects use .name (dot notation), fetch functions return dicts with ['Name']")
                if uses_fetch_functions:
                    print(
                        f"[CODE] Good: Code uses fetch functions (returns dicts with ['Name'] keys)")
                if uses_sdk_directly and uses_fetch_functions:
                    print(
                        f"[CODE] Mixed: Code uses both SDK and fetch functions - may cause confusion")

            state["generated_code"] = result_text
            state["code_explanation"] = "Generated by LLM"
            state["error"] = None
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(
                    f"[CODE] generated code length: {len(result_text)} chars")
                print(
                    f"[CODE] generated code preview:\n{result_text[:500]}...")
        else:
            raise ValueError("No response from LLM")

    except Exception as e:
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"[OUTPUT] ERROR: Coding error: {str(e)}")
        state["generated_code"] = None
        state["code_explanation"] = None
        state["error"] = f"Coding error: {str(e)}"

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(
            f"[OUTPUT] generated_code present: {bool(state.get('generated_code'))}")
        if state.get('generated_code'):
            print(
                f"[OUTPUT] generated_code length: {len(state.get('generated_code', ''))} chars")
            print(
                f"[OUTPUT] generated_code:\n{state.get('generated_code', '')}")
        print(f"[OUTPUT] code_explanation: {state.get('code_explanation')}")
        print(f"[OUTPUT] error: {state.get('error')}")
        print("[NODE: coding_node] END" +
              (" (error)" if state.get('error') else ""))
        print("="*80 + "\n")

    return state

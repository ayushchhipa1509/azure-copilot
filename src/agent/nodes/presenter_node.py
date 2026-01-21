"""
Presenter Node
Formats execution results for display
"""
import os
from src.core.agent_state import AgentState


def format_success_message(result: dict, user_query: str = "") -> str:
    """Format success messages in a readable, structured way"""
    user_query_lower = user_query.lower()
    
    # VNet creation success message
    if "vnet_name" in result or "virtual network" in user_query_lower or "vnet" in user_query_lower:
        output = []
        output.append("✅ Virtual Network Created Successfully!\n")
        output.append("=" * 60)
        
        # VNet Details
        output.append(f"\n📡 Virtual Network: {result.get('vnet_name', 'N/A')}")
        output.append(f"📦 Resource Group: {result.get('resource_group', 'N/A')}")
        
        # Subnets
        if result.get('subnets'):
            output.append(f"\n🌐 Subnets ({len(result['subnets'])}):")
            for subnet in result['subnets']:
                subnet_type = subnet.get('type', 'unknown')
                type_icon = "🔓" if subnet_type == "public" else "🔒"
                output.append(f"   {type_icon} {subnet.get('name', 'N/A')} ({subnet_type})")
                output.append(f"      Address: {subnet.get('address_prefix', 'N/A')}")
        
        # NAT Gateway
        if result.get('nat_gateway'):
            nat = result['nat_gateway']
            output.append(f"\n🚪 NAT Gateway: {nat.get('name', 'N/A')}")
            if nat.get('public_ip') and nat['public_ip'] != "Pending":
                output.append(f"   Public IP: {nat.get('public_ip', 'N/A')}")
            else:
                output.append(f"   Public IP: Pending allocation")
        
        # NSGs
        if result.get('nsgs'):
            output.append(f"\n🛡️  Network Security Groups ({len(result['nsgs'])}):")
            for nsg in result['nsgs']:
                subnet_name = nsg.get('subnet', 'N/A')
                subnet_type = "public" if "public" in subnet_name.lower() else "private"
                type_icon = "🔓" if subnet_type == "public" else "🔒"
                output.append(f"   {type_icon} {nsg.get('name', 'N/A')} (for {subnet_name})")
                if subnet_type == "private":
                    output.append(f"      Security: Allows VNet internal, Denies Internet inbound")
                else:
                    output.append(f"      Security: Allows HTTPS/HTTP/SSH from Internet")
        
        # Route Tables
        if result.get('route_tables'):
            output.append(f"\n🛣️  Route Tables ({len(result['route_tables'])}):")
            for rt in result['route_tables']:
                output.append(f"   📍 {rt.get('name', 'N/A')} (for {rt.get('subnet', 'N/A')})")
        
        output.append("\n" + "=" * 60)
        output.append("✨ All resources created successfully!")
        
        return "\n".join(output)
    
    # Storage Account creation
    elif "storage_account_name" in result or "storage account" in user_query_lower:
        output = []
        output.append("✅ Storage Account Created Successfully!\n")
        output.append("=" * 60)
        output.append(f"\n💾 Storage Account: {result.get('storage_account_name', 'N/A')}")
        output.append(f"📦 Resource Group: {result.get('resource_group', 'N/A')}")
        output.append(f"📍 Location: {result.get('location', 'N/A')}")
        output.append(f"💳 SKU: {result.get('sku', 'N/A')}")
        output.append(f"🔧 Kind: {result.get('kind', 'N/A')}")
        if result.get('message'):
            output.append(f"\nℹ️  Note: {result.get('message')}")
        output.append("\n" + "=" * 60)
        return "\n".join(output)
    
    # Blob Container creation
    elif "container_name" in result or "bucket" in user_query_lower or "blob container" in user_query_lower:
        output = []
        output.append("✅ Blob Container Created Successfully!\n")
        output.append("=" * 60)
        output.append(f"\n🪣 Container Name: {result.get('container_name', 'N/A')}")
        output.append(f"💾 Storage Account: {result.get('storage_account', 'N/A')}")
        output.append(f"📦 Resource Group: {result.get('resource_group', 'N/A')}")
        output.append(f"🔐 Public Access: {result.get('public_access', 'None')}")
        output.append("\n" + "=" * 60)
        return "\n".join(output)
    
    # VM creation
    elif "vm_name" in result or "virtual machine" in user_query_lower:
        output = []
        output.append("✅ Virtual Machine Created Successfully!\n")
        output.append("=" * 60)
        output.append(f"\n🖥️  VM Name: {result.get('vm_name', 'N/A')}")
        output.append(f"📦 Resource Group: {result.get('resource_group', 'N/A')}")
        if result.get('vnet_name'):
            output.append(f"🌐 Virtual Network: {result.get('vnet_name', 'N/A')}")
        if result.get('private_key'):
            output.append(f"\n🔑 SSH Private Key Generated")
            output.append(f"   Save this key securely to access your VM!")
        if result.get('public_ip'):
            output.append(f"🌍 Public IP: {result.get('public_ip', 'Pending')}")
        output.append("\n" + "=" * 60)
        return "\n".join(output)
    
    # Load Balancer creation
    elif "load_balancer_name" in result or "load balancer" in user_query_lower:
        output = []
        output.append("✅ Load Balancer Created Successfully!\n")
        output.append("=" * 60)
        output.append(f"\n⚖️  Load Balancer: {result.get('load_balancer_name', 'N/A')}")
        output.append(f"📦 Resource Group: {result.get('resource_group', 'N/A')}")
        output.append(f"🌍 Public IP: {result.get('public_ip', 'N/A')}")
        output.append("\n" + "=" * 60)
        return "\n".join(output)
    
    # Generic success message
    else:
        output = []
        output.append("✅ Operation Completed Successfully!\n")
        output.append("=" * 60)
        for key, value in result.items():
            if key != "status":
                # Format key name nicely
                formatted_key = key.replace("_", " ").title()
                output.append(f"\n{formatted_key}: {value}")
        output.append("\n" + "=" * 60)
        return "\n".join(output)


def presenter_node(state: AgentState) -> AgentState:
    """Format results for presentation"""
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print("="*80)
        print("[NODE: presenter_node] START")
        print(
            f"[INPUT] execution_result present: {bool(state.get('execution_result'))}")
        print(f"[INPUT] execution_error: {state.get('execution_error')}")

    # Update status if callback available
    if state.get("_status_callback"):
        state["_status_callback"]("📊 Formatting results...")

    if state.get("execution_error"):
        state["formatted_output"] = f"Error: {state['execution_error']}"
    elif state.get("execution_result") is not None:
        result = state["execution_result"]

        if isinstance(result, list):
            # Format as table-ready data (even if empty)
            if len(result) > 0:
                state["formatted_output"] = result
            else:
                # Determine appropriate message based on query type
                user_query = state.get("user_query", "").lower()
                resource_type = state.get("resource_type", "").upper()
                
                if "storage account" in user_query or resource_type == "STORAGE":
                    state["formatted_output"] = "No storage accounts found in your subscription."
                elif "bucket" in user_query or "blob container" in user_query or "container" in user_query or resource_type in ["BUCKET", "CONTAINER"]:
                    state["formatted_output"] = "No blob containers (buckets) found. You need to create a storage account first, then create containers within it."
                elif "vm" in user_query or "virtual machine" in user_query or resource_type == "VM":
                    state["formatted_output"] = "No virtual machines found in your subscription."
                elif "vnet" in user_query or "virtual network" in user_query or resource_type == "VNET":
                    state["formatted_output"] = "No virtual networks found in your subscription."
                elif "subnet" in user_query or resource_type == "SUBNET":
                    state["formatted_output"] = "No subnets found in your subscription."
                elif "nsg" in user_query or "network security group" in user_query or resource_type == "NSG":
                    state["formatted_output"] = "No network security groups found in your subscription."
                elif "load balancer" in user_query or "lb" in user_query or resource_type == "LOAD_BALANCER":
                    state["formatted_output"] = "No load balancers found in your subscription."
                else:
                    state["formatted_output"] = "No results found."
        elif isinstance(result, dict):
            # Format dict result
            if result.get("status") == "success":
                # Format success messages in a readable way
                formatted = format_success_message(result, state.get("user_query", ""))
                state["formatted_output"] = formatted
            else:
                state["formatted_output"] = result
        else:
            state["formatted_output"] = result
    elif state.get("execution_result") is not None and isinstance(state.get("execution_result"), list) and len(state.get("execution_result", [])) == 0:
        # Empty list result
        state["formatted_output"] = "No results found."
    else:
        state["formatted_output"] = "No results returned from execution"

    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(
            f"[OUTPUT] formatted_output type: {type(state.get('formatted_output'))}")
        if isinstance(state.get('formatted_output'), list):
            print(
                f"[OUTPUT] formatted_output length: {len(state.get('formatted_output', []))}")
            if len(state.get('formatted_output', [])) > 0:
                print(
                    f"[OUTPUT] formatted_output preview (first item): {state.get('formatted_output', [])[0] if isinstance(state.get('formatted_output', [])[0], dict) else str(state.get('formatted_output', [])[0])[:200]}")
        elif isinstance(state.get('formatted_output'), dict):
            print(
                f"[OUTPUT] formatted_output keys: {list(state.get('formatted_output', {}).keys())}")
        else:
            print(
                f"[OUTPUT] formatted_output: {str(state.get('formatted_output', ''))[:500]}")
        print("[NODE: presenter_node] END")
        print("="*80 + "\n")

    return state

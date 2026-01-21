"""
Azure Resources Management
Functions for fetching and creating Azure resources
"""
from azure.identity import ClientSecretCredential
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.storage import StorageManagementClient
from azure.storage.blob import BlobServiceClient
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend
import os


def get_azure_credentials():
    """Get Azure credentials from environment variables"""
    return ClientSecretCredential(
        tenant_id=os.getenv("AZURE_TENANT_ID"),
        client_id=os.getenv("AZURE_CLIENT_ID"),
        client_secret=os.getenv("AZURE_CLIENT_SECRET")
    )


def get_subscription_id():
    """Get Azure subscription ID from environment variables"""
    return os.getenv("AZURE_SUBSCRIPTION_ID")


def generate_ssh_key_pair():
    """Generate SSH key pair for VM"""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    public_key = private_key.public_key()
    public_ssh = public_key.public_bytes(
        encoding=serialization.Encoding.OpenSSH,
        format=serialization.PublicFormat.OpenSSH
    )

    return private_pem.decode('utf-8'), public_ssh.decode('utf-8')


def fetch_virtual_machines(credential, subscription_id):
    """Fetch all virtual machines"""
    compute_client = ComputeManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    rg_count = 0
    vm_count = 0

    for rg in resource_client.resource_groups.list():
        rg_count += 1
        rg_name = rg.name
        if not rg_name:
            continue

        try:
            for vm in compute_client.virtual_machines.list(rg_name):
                vm_count += 1
                try:
                    # Get basic VM info without instance view to avoid permission issues
                    results.append({
                        "Name": vm.name,
                        "ResourceGroup": rg_name,
                        "Location": vm.location,
                        "Size": vm.hardware_profile.vm_size if vm.hardware_profile else "N/A",
                        "OS": vm.storage_profile.os_disk.os_type.value if vm.storage_profile and vm.storage_profile.os_disk and vm.storage_profile.os_disk.os_type else "N/A",
                        "ID": vm.id
                    })
                except Exception as e:
                    # Fallback to basic info if detailed info fails
                    results.append({
                        "Name": vm.name,
                        "ResourceGroup": rg_name,
                        "Location": vm.location,
                        "Size": "Unknown",
                        "OS": "Unknown",
                        "ID": vm.id
                    })
        except Exception as e:
            # Log the error but continue with other resource groups
            print(
                f"Warning: Could not list VMs in resource group {rg_name}: {e}")
            continue

    return results


def fetch_virtual_networks(credential, subscription_id):
    """Fetch all virtual networks"""
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        try:
            for vnet in network_client.virtual_networks.list(rg.name):
                results.append({
                    "Name": vnet.name,
                    "ResourceGroup": rg.name,
                    "Location": vnet.location,
                    "AddressSpace": ", ".join(vnet.address_space.address_prefixes) if vnet.address_space and vnet.address_space.address_prefixes else "N/A",
                    "Subnets": len(vnet.subnets) if vnet.subnets else 0,
                    "ID": vnet.id
                })
        except Exception:
            continue
    return results


def fetch_subnets(credential, subscription_id):
    """Fetch all subnets"""
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        try:
            for vnet in network_client.virtual_networks.list(rg.name):
                if vnet.subnets:
                    for subnet in vnet.subnets:
                        subnet_details = network_client.subnets.get(
                            rg.name, vnet.name, subnet.name)
                        results.append({
                            "Name": subnet.name,
                            "VirtualNetwork": vnet.name,
                            "ResourceGroup": rg.name,
                            "AddressPrefix": subnet_details.address_prefix,
                            "ID": subnet_details.id
                        })
        except Exception:
            continue
    return results


def fetch_network_security_groups(credential, subscription_id):
    """Fetch all network security groups"""
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        try:
            for nsg in network_client.network_security_groups.list(rg.name):
                results.append({
                    "Name": nsg.name,
                    "ResourceGroup": rg.name,
                    "Location": nsg.location,
                    "SecurityRules": len(nsg.security_rules) if nsg.security_rules else 0,
                    "ID": nsg.id
                })
        except Exception:
            continue
    return results


def fetch_nsg_rules(credential, subscription_id, source_address=None, direction=None, port=None, access=None):
    """
    Fetch NSG rules with optional filtering

    Args:
        credential: Azure credential object
        subscription_id: Azure subscription ID
        source_address: Filter by source address (e.g., "0.0.0.0/0", "0.0.0.0")
        direction: Filter by direction ("Inbound" or "Outbound")
        port: Filter by destination port (e.g., 80, 443, "80", "443")
        access: Filter by access ("Allow" or "Deny")

    Returns:
        List of dictionaries with NSG rule details
    """
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        try:
            for nsg in network_client.network_security_groups.list(rg.name):
                nsg_details = network_client.network_security_groups.get(
                    rg.name, nsg.name)
                if nsg_details.security_rules:
                    for rule in nsg_details.security_rules:
                        # Apply filters
                        match = True

                        # Filter by source address
                        if source_address and match:
                            if not rule.source_address_prefix:
                                match = False
                            else:
                                # Check if source_address is in the prefix (supports CIDR and exact matches)
                                if source_address not in rule.source_address_prefix and rule.source_address_prefix != "*":
                                    match = False

                        # Filter by direction
                        if direction and match:
                            if rule.direction and rule.direction.lower() != direction.lower():
                                match = False

                        # Filter by port (destination port)
                        if port and match:
                            port_str = str(port)
                            rule_port = rule.destination_port_range or "*"
                            if rule_port != "*" and port_str not in rule_port:
                                # Check if port is in a range (e.g., "80-90")
                                if "-" in rule_port:
                                    port_range = rule_port.split("-")
                                    try:
                                        if not (int(port_range[0]) <= int(port_str) <= int(port_range[1])):
                                            match = False
                                    except ValueError:
                                        match = False
                                else:
                                    match = False

                        # Filter by access
                        if access and match:
                            if rule.access and rule.access.lower() != access.lower():
                                match = False

                        if match:
                            results.append({
                                "Name": rule.name,
                                "NSG": nsg.name,
                                "ResourceGroup": rg.name,
                                "Priority": rule.priority,
                                "Direction": rule.direction,
                                "Access": rule.access,
                                "Protocol": rule.protocol,
                                "SourceAddressPrefix": rule.source_address_prefix or "*",
                                "SourcePortRange": rule.source_port_range or "*",
                                "DestinationAddressPrefix": rule.destination_address_prefix or "*",
                                "DestinationPortRange": rule.destination_port_range or "*"
                            })
        except Exception:
            continue
    return results


def fetch_storage_accounts(credential, subscription_id):
    """Fetch all storage accounts"""
    storage_client = StorageManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        try:
            for sa in storage_client.storage_accounts.list_by_resource_group(rg.name):
                results.append({
                    "Name": sa.name,
                    "ResourceGroup": rg.name,
                    "Location": sa.location,
                    "SKU": sa.sku.name.value if sa.sku and hasattr(sa.sku.name, 'value') else str(sa.sku.name) if sa.sku else "N/A",
                    "Kind": sa.kind.value if hasattr(sa.kind, 'value') else str(sa.kind),
                    "ID": sa.id
                })
        except Exception:
            continue
    return results


def create_storage_account(credential, subscription_id, resource_group, storage_account_name, location, sku="Standard_LRS", kind="StorageV2"):
    """
    Create a storage account in Azure.

    Args:
        credential: Azure credential object
        subscription_id: Azure subscription ID
        resource_group: Resource group name (will be created if doesn't exist)
        storage_account_name: Name of the storage account (must be globally unique, 3-24 chars, lowercase alphanumeric)
        location: Azure location (e.g., "eastus")
        sku: SKU name (default: "Standard_LRS" - options: Standard_LRS, Standard_GRS, Standard_RAGRS, Standard_ZRS, Premium_LRS)
        kind: Storage account kind (default: "StorageV2" - options: Storage, StorageV2, BlobStorage)

    Returns:
        dict with status and storage account details
    """
    storage_client = StorageManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    # Normalize storage account name: must be lowercase, alphanumeric only, 3-24 chars
    # Remove any non-alphanumeric characters and convert to lowercase
    storage_account_name = ''.join(
        c for c in storage_account_name.lower() if c.isalnum())

    # Validate length
    if len(storage_account_name) < 3:
        raise Exception(
            f"Storage account name must be at least 3 characters after normalization. Got: '{storage_account_name}'")
    if len(storage_account_name) > 24:
        # Truncate to 24 chars
        storage_account_name = storage_account_name[:24]
        print(
            f"Warning: Storage account name truncated to 24 characters: '{storage_account_name}'")

    # Create resource group if not exists
    try:
        resource_client.resource_groups.get(resource_group)
    except Exception:
        resource_client.resource_groups.create_or_update(
            resource_group, {"location": location})

    # Import SKU and Kind enums
    from azure.mgmt.storage.models import Sku, SkuName, Kind, StorageAccountCreateParameters

    # Map SKU string to enum
    sku_map = {
        "Standard_LRS": SkuName.STANDARD_LRS,
        "Standard_GRS": SkuName.STANDARD_GRS,
        "Standard_RAGRS": SkuName.STANDARD_RAGRS,
        "Standard_ZRS": SkuName.STANDARD_ZRS,
        "Premium_LRS": SkuName.PREMIUM_LRS
    }
    sku_name = sku_map.get(sku, SkuName.STANDARD_LRS)

    # Map Kind string to enum
    kind_map = {
        "Storage": Kind.STORAGE,
        "StorageV2": Kind.STORAGE_V2,
        "BlobStorage": Kind.BLOB_STORAGE
    }
    kind_enum = kind_map.get(kind, Kind.STORAGE_V2)

    # Check if storage account already exists (globally unique check)
    try:
        # Try to get the storage account to see if it exists
        existing = storage_client.storage_accounts.get(
            resource_group, storage_account_name)
        # If we get here, it exists in this resource group
        return {
            "status": "success",
            "message": f"Storage account '{storage_account_name}' already exists",
            "storage_account_name": existing.name,
            "resource_group": resource_group,
            "location": existing.location,
            "sku": str(existing.sku.name) if existing.sku else sku,
            "kind": str(existing.kind) if existing.kind else kind
        }
    except Exception:
        # Account doesn't exist in this RG, proceed with creation
        pass

    # Create storage account - try with the requested name first, then try alternatives if taken
    import random
    import string

    attempts = 0
    max_attempts = 3
    current_name = storage_account_name
    created = False
    original_name = storage_account_name

    while attempts < max_attempts and not created:
        try:
            poller = storage_client.storage_accounts.begin_create(
                resource_group,
                current_name,
                StorageAccountCreateParameters(
                    sku=Sku(name=sku_name),
                    kind=kind_enum,
                    location=location
                )
            )
            storage_account = poller.result()
            created = True
            storage_account_name = current_name  # Use the successfully created name
            if current_name != original_name:
                print(
                    f"Note: '{original_name}' was taken globally. Created storage account as '{current_name}' instead.")
        except Exception as e:
            error_msg = str(e)
            # If name is already taken globally, try with a random suffix
            if "already taken" in error_msg.lower() or "StorageAccountAlreadyTaken" in error_msg:
                attempts += 1
                if attempts < max_attempts:
                    # Generate a unique name with random suffix
                    base_name = original_name[:16] if len(
                        # Keep base short
                        original_name) <= 16 else original_name[:16]
                    suffix = ''.join(random.choices(
                        string.ascii_lowercase + string.digits, k=8))
                    current_name = base_name + suffix
                    if len(current_name) > 24:
                        current_name = current_name[:24]
                    continue
                else:
                    # All attempts failed, provide helpful error
                    error_msg = f"Storage account name '{original_name}' is already taken globally (across ALL Azure subscriptions worldwide). "
                    error_msg += f"Tried {max_attempts} variations but all were taken. "
                    error_msg += f"Please use a more unique name with random characters. Example: '{original_name}{''.join(random.choices(string.digits, k=8))}'"
                    raise Exception(error_msg)
            else:
                # Some other error, raise it
                raise Exception(error_msg)

    return {
        "status": "success",
        "storage_account_name": storage_account.name,
        "resource_group": resource_group,
        "location": storage_account.location,
        "sku": str(storage_account.sku.name) if storage_account.sku else sku,
        "kind": str(storage_account.kind) if storage_account.kind else kind
    }


def fetch_blob_containers(credential, subscription_id):
    """
    Fetch all blob containers (buckets) across all storage accounts.
    In Azure, blob containers are equivalent to S3 buckets.
    """
    storage_client = StorageManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        try:
            for sa in storage_client.storage_accounts.list_by_resource_group(rg.name):
                try:
                    # Get storage account keys
                    keys = storage_client.storage_accounts.list_keys(
                        rg.name, sa.name)
                    if keys.keys:
                        # Use the first key
                        account_key = keys.keys[0].value
                        # Create blob service client
                        connection_string = f"DefaultEndpointsProtocol=https;AccountName={sa.name};AccountKey={account_key};EndpointSuffix=core.windows.net"
                        blob_service_client = BlobServiceClient.from_connection_string(
                            connection_string)

                        # List all containers
                        containers = blob_service_client.list_containers()
                        for container in containers:
                            results.append({
                                "Name": container.name,
                                "StorageAccount": sa.name,
                                "ResourceGroup": rg.name,
                                "PublicAccess": container.public_access or "None",
                                "LastModified": str(container.last_modified) if container.last_modified else "N/A",
                                "ETag": container.etag if container.etag else "N/A"
                            })
                except Exception as e:
                    # Skip if we can't access this storage account
                    print(
                        f"Warning: Could not list containers in storage account {sa.name}: {e}")
                    continue
        except Exception:
            continue
    return results


def create_blob_container(credential, subscription_id, storage_account_name, container_name, resource_group=None, public_access="None"):
    """
    Create a blob container (bucket) in a storage account.

    Args:
        credential: Azure credential object
        subscription_id: Azure subscription ID
        storage_account_name: Name of the storage account
        container_name: Name of the container (bucket) to create
        resource_group: Resource group name (optional, will search if not provided)
        public_access: Public access level ("None", "Blob", "Container")

    Returns:
        dict with status and container details
    """
    storage_client = StorageManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    # Normalize storage account name (lowercase, alphanumeric only)
    original_name = storage_account_name
    storage_account_name_normalized = ''.join(
        c for c in storage_account_name.lower() if c.isalnum())

    # Find storage account if resource group not provided
    if not resource_group:
        found_account = None
        found_rg = None

        # First, try exact match (case-sensitive)
        for rg in resource_client.resource_groups.list():
            try:
                sa = storage_client.storage_accounts.get(
                    rg.name, storage_account_name)
                found_account = sa
                found_rg = rg.name
                break
            except Exception:
                continue

        # If not found, try case-insensitive match
        if not found_account:
            for rg in resource_client.resource_groups.list():
                try:
                    for sa in storage_client.storage_accounts.list_by_resource_group(rg.name):
                        # Compare normalized names
                        sa_name_normalized = ''.join(
                            c for c in sa.name.lower() if c.isalnum())
                        if sa_name_normalized == storage_account_name_normalized:
                            found_account = sa
                            found_rg = rg.name
                            # Use actual name (case-sensitive)
                            storage_account_name = sa.name
                            break
                    if found_account:
                        break
                except Exception:
                    continue

        if found_account and found_rg:
            resource_group = found_rg
        else:
            # List available storage accounts for better error message
            available_accounts = []
            try:
                for rg in resource_client.resource_groups.list():
                    try:
                        for sa in storage_client.storage_accounts.list_by_resource_group(rg.name):
                            available_accounts.append(
                                f"{sa.name} (in {rg.name})")
                    except Exception:
                        continue
            except Exception:
                pass

            error_msg = f"Storage account '{original_name}' not found"
            if available_accounts:
                # Show first 10
                error_msg += f". Available storage accounts: {', '.join(available_accounts[:10])}"
                if len(available_accounts) > 10:
                    error_msg += f" (and {len(available_accounts) - 10} more)"
            else:
                error_msg += ". No storage accounts found in your subscription."
            raise Exception(error_msg)

    # Get storage account keys
    keys = storage_client.storage_accounts.list_keys(
        resource_group, storage_account_name)
    if not keys.keys:
        raise Exception(
            f"Could not retrieve keys for storage account '{storage_account_name}'")

    account_key = keys.keys[0].value
    connection_string = f"DefaultEndpointsProtocol=https;AccountName={storage_account_name};AccountKey={account_key};EndpointSuffix=core.windows.net"

    # Create blob service client and container
    blob_service_client = BlobServiceClient.from_connection_string(
        connection_string)

    # Map public_access string to Azure enum
    from azure.storage.blob import PublicAccess
    access_map = {
        "None": None,  # Use None instead of PublicAccess.OFF for no public access
        "Blob": PublicAccess.BLOB,
        "Container": PublicAccess.CONTAINER
    }
    # Default to None (no public access)
    public_access_enum = access_map.get(public_access, None)

    # Create container
    if public_access_enum is None:
        # No public access - don't pass the parameter or pass None explicitly
        container_client = blob_service_client.create_container(
            name=container_name)
    else:
        # Public access specified
        container_client = blob_service_client.create_container(
            name=container_name,
            public_access=public_access_enum
        )

    return {
        "status": "success",
        "container_name": container_name,
        "storage_account": storage_account_name,
        "resource_group": resource_group,
        "public_access": public_access
    }


def fetch_resource_groups(credential, subscription_id):
    """Fetch all resource groups"""
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        results.append({
            "Name": rg.name,
            "Location": rg.location,
            "ID": rg.id
        })
    return results


def fetch_load_balancers(credential, subscription_id):
    """Fetch all load balancers"""
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    results = []
    for rg in resource_client.resource_groups.list():
        try:
            for lb in network_client.load_balancers.list(rg.name):
                results.append({
                    "Name": lb.name,
                    "ResourceGroup": rg.name,
                    "Location": lb.location,
                    "SKU": lb.sku.name.value if lb.sku and hasattr(lb.sku.name, 'value') else str(lb.sku.name) if lb.sku else "N/A",
                    "Frontend IPs": len(lb.frontend_ip_configurations) if lb.frontend_ip_configurations else 0,
                    "Backend Pools": len(lb.backend_address_pools) if lb.backend_address_pools else 0,
                    "ID": lb.id
                })
        except Exception:
            continue
    return results


def create_virtual_machine(credential, subscription_id, resource_group, vm_name, location, vm_size="Standard_B1s", admin_username="azureuser"):
    """Create a virtual machine"""
    compute_client = ComputeManagementClient(credential, subscription_id)
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    # Generate SSH key
    private_key, public_key = generate_ssh_key_pair()

    # Create resource group if not exists
    try:
        resource_client.resource_groups.get(resource_group)
    except Exception:
        resource_client.resource_groups.create_or_update(
            resource_group, {"location": location})

    # Create VNet and subnet
    vnet_name = f"{vm_name}-vnet"
    subnet_name = f"{vm_name}-subnet"

    poller = network_client.virtual_networks.begin_create_or_update(
        resource_group,
        vnet_name,
        {
            "location": location,
            "address_space": {"address_prefixes": ["10.0.0.0/16"]}
        }
    )
    vnet_result = poller.result()

    poller = network_client.subnets.begin_create_or_update(
        resource_group,
        vnet_name,
        subnet_name,
        {"address_prefix": "10.0.0.0/24"}
    )
    subnet_result = poller.result()

    # Create public IP
    public_ip_name = f"{vm_name}-ip"
    poller = network_client.public_ip_addresses.begin_create_or_update(
        resource_group,
        public_ip_name,
        {
            "location": location,
            "public_ip_allocation_method": "Dynamic"
        }
    )
    public_ip_result = poller.result()

    # Create NIC
    nic_name = f"{vm_name}-nic"
    poller = network_client.network_interfaces.begin_create_or_update(
        resource_group,
        nic_name,
        {
            "location": location,
            "ip_configurations": [{
                "name": "ipconfig1",
                "subnet": {"id": subnet_result.id},
                "public_ip_address": {"id": public_ip_result.id}
            }]
        }
    )
    nic_result = poller.result()

    # Create VM
    poller = compute_client.virtual_machines.begin_create_or_update(
        resource_group,
        vm_name,
        {
            "location": location,
            "hardware_profile": {"vm_size": vm_size},
            "storage_profile": {
                "image_reference": {
                    "publisher": "Canonical",
                    "offer": "0001-com-ubuntu-server-jammy",
                    "sku": "22_04-lts-gen2",
                    "version": "latest"
                },
                "os_disk": {
                    "create_option": "FromImage",
                    "managed_disk": {"storage_account_type": "Premium_LRS"}
                }
            },
            "os_profile": {
                "computer_name": vm_name,
                "admin_username": admin_username,
                "linux_configuration": {
                    "disable_password_authentication": True,
                    "ssh": {
                        "public_keys": [{
                            "path": f"/home/{admin_username}/.ssh/authorized_keys",
                            "key_data": public_key
                        }]
                    }
                }
            },
            "network_profile": {
                "network_interfaces": [{"id": nic_result.id}]
            }
        }
    )
    vm_result = poller.result()

    return {
        "status": "success",
        "vm_name": vm_result.name,
        "resource_group": resource_group,
        "private_key": private_key
    }


def create_virtual_machine_in_vnet(credential, subscription_id, resource_group, vm_name, vnet_name, location, vm_size="Standard_B1s", admin_username="azureuser"):
    """Create a virtual machine in an existing VNet"""
    compute_client = ComputeManagementClient(credential, subscription_id)
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    # Generate SSH key
    private_key, public_key = generate_ssh_key_pair()

    # Create resource group if not exists
    try:
        resource_client.resource_groups.get(resource_group)
    except Exception:
        resource_client.resource_groups.create_or_update(
            resource_group, {"location": location})

    # Find existing VNet
    vnet = None
    for rg in resource_client.resource_groups.list():
        try:
            vnet_result = network_client.virtual_networks.get(
                rg.name, vnet_name)
            vnet = vnet_result
            break
        except Exception:
            continue

    if not vnet:
        raise Exception(f"VNet '{vnet_name}' not found")

    # Find or create subnet in the VNet
    subnet = None
    try:
        subnet = network_client.subnets.get(
            resource_group, vnet_name, "default")
    except Exception:
        # Create default subnet if it doesn't exist
        poller = network_client.subnets.begin_create_or_update(
            resource_group,
            vnet_name,
            "default",
            {"address_prefix": "10.0.0.0/24"}
        )
        subnet = poller.result()

    # Create public IP
    public_ip_name = f"{vm_name}-ip"
    poller = network_client.public_ip_addresses.begin_create_or_update(
        resource_group,
        public_ip_name,
        {
            "location": location,
            "public_ip_allocation_method": "Dynamic",
            "sku": {"name": "Basic"}
        }
    )
    public_ip_result = poller.result()

    # Create NIC
    nic_name = f"{vm_name}-nic"
    poller = network_client.network_interfaces.begin_create_or_update(
        resource_group,
        nic_name,
        {
            "location": location,
            "ip_configurations": [{
                "name": "ipconfig1",
                "subnet": {"id": subnet.id},
                "public_ip_address": {"id": public_ip_result.id}
            }]
        }
    )
    nic_result = poller.result()

    # Create VM
    poller = compute_client.virtual_machines.begin_create_or_update(
        resource_group,
        vm_name,
        {
            "location": location,
            "hardware_profile": {"vm_size": vm_size},
            "storage_profile": {
                "image_reference": {
                    "publisher": "Canonical",
                    "offer": "0001-com-ubuntu-server-jammy",
                    "sku": "22_04-lts-gen2",
                    "version": "latest"
                },
                "os_disk": {
                    "create_option": "FromImage",
                    "managed_disk": {"storage_account_type": "Premium_LRS"}
                }
            },
            "os_profile": {
                "computer_name": vm_name,
                "admin_username": admin_username,
                "linux_configuration": {
                    "disable_password_authentication": True,
                    "ssh": {
                        "public_keys": [{
                            "path": f"/home/{admin_username}/.ssh/authorized_keys",
                            "key_data": public_key
                        }]
                    }
                }
            },
            "network_profile": {
                "network_interfaces": [{"id": nic_result.id}]
            }
        }
    )
    vm_result = poller.result()

    return {
        "status": "success",
        "vm_name": vm_result.name,
        "resource_group": resource_group,
        "vnet_name": vnet_name,
        "private_key": private_key,
        "public_ip": public_ip_result.ip_address if hasattr(public_ip_result, 'ip_address') and public_ip_result.ip_address else "Pending"
    }


def create_load_balancer(credential, subscription_id, resource_group, lb_name, location):
    """Create a load balancer"""
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    # Create resource group if not exists
    try:
        resource_client.resource_groups.get(resource_group)
    except Exception:
        resource_client.resource_groups.create_or_update(
            resource_group, {"location": location})

    # Create public IP
    public_ip_name = f"{lb_name}-ip"
    poller = network_client.public_ip_addresses.begin_create_or_update(
        resource_group,
        public_ip_name,
        {
            "location": location,
            "public_ip_allocation_method": "Static",
            "sku": {"name": "Standard"}
        }
    )
    public_ip_result = poller.result()

    # Create load balancer
    poller = network_client.load_balancers.begin_create_or_update(
        resource_group,
        lb_name,
        {
            "location": location,
            "sku": {"name": "Standard"},
            "frontend_ip_configurations": [{
                "name": "LoadBalancerFrontEnd",
                "public_ip_address": {"id": public_ip_result.id}
            }],
            "backend_address_pools": [{
                "name": "BackendPool"
            }],
            "load_balancing_rules": [{
                "name": "LBRule",
                "frontend_ip_configuration": {"id": f"/subscriptions/{subscription_id}/resourceGroups/{resource_group}/providers/Microsoft.Network/loadBalancers/{lb_name}/frontendIPConfigurations/LoadBalancerFrontEnd"},
                "backend_address_pool": {"id": f"/subscriptions/{subscription_id}/resourceGroups/{resource_group}/providers/Microsoft.Network/loadBalancers/{lb_name}/backendAddressPools/BackendPool"},
                "protocol": "Tcp",
                "frontend_port": 80,
                "backend_port": 80,
                "enable_floating_ip": False,
                "idle_timeout_in_minutes": 4
            }]
        }
    )
    lb_result = poller.result()

    return {
        "status": "success",
        "load_balancer_name": lb_result.name,
        "resource_group": resource_group,
        "public_ip": public_ip_result.ip_address
    }


def create_virtual_network_with_subnets(
    credential, subscription_id, resource_group, vnet_name, location,
    address_space="10.0.0.0/16",
    subnets=None,
    create_nat_gateway=False,
    create_nsg_rules=False,
    create_route_table=False
):
    """
    Create a virtual network with multiple subnets, optional NAT Gateway, NSG rules, and route tables.

    FOLLOWS PROPER AZURE ARCHITECTURE:
    1. Create VNet (empty, no subnets yet)
    2. Create NSGs (separate, one per subnet type)
    3. Create Subnets (associate NSGs)
    4. Create NAT Gateway (if requested)
    5. Attach NAT Gateway to Private Subnet (update subnet)

    Args:
        credential: Azure credential object
        subscription_id: Azure subscription ID
        resource_group: Resource group name
        vnet_name: Virtual network name
        location: Azure location (e.g., "eastus")
        address_space: VNet address space (default: "10.0.0.0/16")
        subnets: List of subnet configs, e.g. [
            {"name": "public-subnet", "address_prefix": "10.0.1.0/24", "type": "public"},
            {"name": "private-subnet", "address_prefix": "10.0.2.0/24", "type": "private"}
        ]
        create_nat_gateway: If True, create NAT Gateway for private subnets
        create_nsg_rules: If True, create NSG with basic rules for subnets
        create_route_table: If True, create route table for subnets

    Returns:
        dict with status and created resources
    """
    network_client = NetworkManagementClient(credential, subscription_id)
    resource_client = ResourceManagementClient(credential, subscription_id)

    # Default subnets if not provided
    if subnets is None:
        subnets = [
            {"name": "public-subnet", "address_prefix": "10.0.1.0/24", "type": "public"},
            {"name": "private-subnet", "address_prefix": "10.0.2.0/24", "type": "private"}
        ]

    # Create resource group if not exists
    try:
        resource_client.resource_groups.get(resource_group)
    except Exception:
        resource_client.resource_groups.create_or_update(
            resource_group, {"location": location})

    created_resources = {
        "vnet_name": vnet_name,
        "resource_group": resource_group,
        "subnets": [],
        "nat_gateway": None,
        "nsgs": [],
        "route_tables": []
    }

    # ============================================
    # STEP 1: Create VNet (EMPTY - no subnets yet)
    # ============================================
    poller = network_client.virtual_networks.begin_create_or_update(
        resource_group,
        vnet_name,
        {
            "location": location,
            "address_space": {"address_prefixes": [address_space]}
            # NO subnets here - we'll create them separately
        }
    )
    vnet_result = poller.result()
    if os.getenv("DEBUG_AGENT", "").lower() == "true":
        print(f"✓ Created VNet: {vnet_name}")

    # ============================================
    # STEP 2: Create NSGs (separate, before subnets)
    # ============================================
    nsg_ids = {}
    if create_nsg_rules:
        for subnet in subnets:
            nsg_name = f"{vnet_name}-{subnet['name']}-nsg"
            subnet_type = subnet.get('type', 'public').lower()

            # Different rules for public vs private subnets
            if subnet_type == 'public':
                # PUBLIC SUBNET: Allow Internet traffic on common ports
                security_rules = [
                    {
                        "name": "AllowHTTPS",
                        "priority": 100,
                        "direction": "Inbound",
                        "access": "Allow",
                        "protocol": "Tcp",
                        "source_address_prefix": "*",
                        "source_port_range": "*",
                        "destination_address_prefix": "*",
                        "destination_port_range": "443"
                    },
                    {
                        "name": "AllowHTTP",
                        "priority": 110,
                        "direction": "Inbound",
                        "access": "Allow",
                        "protocol": "Tcp",
                        "source_address_prefix": "*",
                        "source_port_range": "*",
                        "destination_address_prefix": "*",
                        "destination_port_range": "80"
                    },
                    {
                        "name": "AllowSSH",
                        "priority": 120,
                        "direction": "Inbound",
                        "access": "Allow",
                        "protocol": "Tcp",
                        "source_address_prefix": "*",
                        "source_port_range": "*",
                        "destination_address_prefix": "*",
                        "destination_port_range": "22"
                    }
                ]
            else:  # PRIVATE SUBNET: Truly private - NO Internet access
                # PRIVATE SUBNET NSG Rules:
                # 1. Allow VNet internal communication
                # 2. Explicitly deny Internet (for auditability)
                # 3. NO SSH/HTTP/HTTPS from Internet allowed
                security_rules = [
                    {
                        "name": "AllowVNetInternal",
                        "priority": 100,
                        "direction": "Inbound",
                        "access": "Allow",
                        "protocol": "*",
                        "source_address_prefix": "VirtualNetwork",
                        "source_port_range": "*",
                        "destination_address_prefix": "*",
                        "destination_port_range": "*"
                    },
                    {
                        "name": "DenyInternetInbound",
                        "priority": 200,
                        "direction": "Inbound",
                        "access": "Deny",
                        "protocol": "*",
                        "source_address_prefix": "Internet",
                        "source_port_range": "*",
                        "destination_address_prefix": "*",
                        "destination_port_range": "*"
                    }
                ]
                # Outbound rules for private subnet (allow outbound via NAT Gateway)
                security_rules.append({
                    "name": "AllowInternetOutbound",
                    "priority": 100,
                    "direction": "Outbound",
                    "access": "Allow",
                    "protocol": "*",
                    "source_address_prefix": "*",
                    "source_port_range": "*",
                    "destination_address_prefix": "Internet",
                    "destination_port_range": "*"
                })

            poller = network_client.network_security_groups.begin_create_or_update(
                resource_group,
                nsg_name,
                {
                    "location": location,
                    "security_rules": security_rules
                }
            )
            nsg = poller.result()
            nsg_ids[subnet['name']] = nsg.id
            created_resources["nsgs"].append({
                "name": nsg.name,
                "subnet": subnet['name'],
                "id": nsg.id
            })
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"✓ Created NSG: {nsg_name}")

    # ============================================
    # STEP 3: Create Route Tables (if requested)
    # ============================================
    route_table_ids = {}
    if create_route_table:
        for subnet in subnets:
            route_table_name = f"{vnet_name}-{subnet['name']}-rt"
            routes = [
                {
                    "name": "InternetRoute",
                    "address_prefix": "0.0.0.0/0",
                    "next_hop_type": "Internet"
                }
            ]

            poller = network_client.route_tables.begin_create_or_update(
                resource_group,
                route_table_name,
                {
                    "location": location,
                    "routes": routes
                }
            )
            route_table = poller.result()
            route_table_ids[subnet['name']] = route_table.id
            created_resources["route_tables"].append({
                "name": route_table.name,
                "subnet": subnet['name'],
                "id": route_table.id
            })
            if os.getenv("DEBUG_AGENT", "").lower() == "true":
                print(f"✓ Created Route Table: {route_table_name}")

    # ============================================
    # STEP 4: Create Subnets (associate NSGs, but NOT NAT yet)
    # ============================================
    for subnet in subnets:
        subnet_config = {
            "address_prefix": subnet['address_prefix']
        }

        # Attach NSG if created
        if create_nsg_rules and subnet['name'] in nsg_ids:
            subnet_config["network_security_group"] = {
                "id": nsg_ids[subnet['name']]
            }

        # Attach Route Table if created
        if create_route_table and subnet['name'] in route_table_ids:
            subnet_config["route_table"] = {
                "id": route_table_ids[subnet['name']]
            }

        # NOTE: We do NOT attach NAT Gateway here - that comes later

        poller = network_client.subnets.begin_create_or_update(
            resource_group,
            vnet_name,
            subnet['name'],
            subnet_config
        )
        subnet_result = poller.result()
        created_resources["subnets"].append({
            "name": subnet_result.name,
            "address_prefix": subnet_result.address_prefix,
            "type": subnet.get('type', 'unknown'),
            "id": subnet_result.id
        })
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"✓ Created Subnet: {subnet['name']}")

    # ============================================
    # STEP 5: Create NAT Gateway (if requested)
    # ============================================
    nat_gateway_id = None
    if create_nat_gateway:
        # Create Public IP for NAT Gateway
        nat_public_ip_name = f"{vnet_name}-nat-ip"
        poller = network_client.public_ip_addresses.begin_create_or_update(
            resource_group,
            nat_public_ip_name,
            {
                "location": location,
                "public_ip_allocation_method": "Static",
                "sku": {"name": "Standard"}
            }
        )
        nat_public_ip = poller.result()
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"✓ Created Public IP for NAT: {nat_public_ip_name}")

        # Create NAT Gateway
        nat_gateway_name = f"{vnet_name}-nat-gateway"
        poller = network_client.nat_gateways.begin_create_or_update(
            resource_group,
            nat_gateway_name,
            {
                "location": location,
                "sku": {"name": "Standard"},
                "public_ip_addresses": [{"id": nat_public_ip.id}]
            }
        )
        nat_gateway = poller.result()
        nat_gateway_id = nat_gateway.id
        created_resources["nat_gateway"] = {
            "name": nat_gateway.name,
            "id": nat_gateway.id,
            "public_ip": nat_public_ip.ip_address if hasattr(nat_public_ip, 'ip_address') and nat_public_ip.ip_address else "Pending"
        }
        if os.getenv("DEBUG_AGENT", "").lower() == "true":
            print(f"✓ Created NAT Gateway: {nat_gateway_name}")

        # ============================================
        # STEP 6: Attach NAT Gateway to Private Subnets (UPDATE existing subnet)
        # ============================================
        for subnet in subnets:
            if subnet.get('type', '').lower() == 'private':
                # Get existing subnet
                existing_subnet = network_client.subnets.get(
                    resource_group,
                    vnet_name,
                    subnet['name']
                )

                # Update subnet to attach NAT Gateway
                existing_subnet.nat_gateway = {"id": nat_gateway_id}

                # Update the subnet
                poller = network_client.subnets.begin_create_or_update(
                    resource_group,
                    vnet_name,
                    subnet['name'],
                    existing_subnet
                )
                updated_subnet = poller.result()
                if os.getenv("DEBUG_AGENT", "").lower() == "true":
                    print(
                        f"✓ Attached NAT Gateway to subnet: {subnet['name']}")

    return {
        "status": "success",
        **created_resources
    }

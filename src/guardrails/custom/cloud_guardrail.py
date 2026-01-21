"""
Custom Cloud Guardrail
Cloud-specific safety, resource protection, multi-cloud support
"""
import time
from typing import Dict, Any, List
from ..base import BaseGuardrail, GuardrailResult


class CustomCloudGuardrail(BaseGuardrail):
    """Custom guardrail for cloud-specific safety"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.protected_environments = self.config.get('protected_environments', ['prod', 'production'])
        self.dangerous_operations = self.config.get('dangerous_operations', ['delete', 'terminate', 'destroy'])
        self.max_cost = self.config.get('max_cost', 1000)
        self.allowed_regions = self.config.get('allowed_regions', [])  # Empty = all allowed
    
    async def validate(self, action: Dict[str, Any]) -> GuardrailResult:
        """
        Validate action with multiple checks
        
        Args:
            action: Dictionary with operation, resource_type, environment, etc.
        
        Returns:
            GuardrailResult
        """
        start_time = time.time()
        checks = []
        
        # 1. Resource Protection Check
        resource_check = self._check_protected_resource(action)
        checks.append(resource_check)
        
        # 2. Operation Safety Check
        operation_check = self._check_dangerous_operation(action)
        checks.append(operation_check)
        
        # 3. Cost Check
        cost_check = self._check_cost(action)
        checks.append(cost_check)
        
        # 4. Region Check
        region_check = self._check_region(action)
        checks.append(region_check)
        
        # 5. Resource Type Check
        resource_type_check = self._check_resource_type(action)
        checks.append(resource_type_check)
        
        # Aggregate results
        all_passed = all(c.get('passed', False) for c in checks)
        execution_time = (time.time() - start_time) * 1000
        
        # Calculate risk score
        risk_score = 0
        if not all_passed:
            failed_checks = [c for c in checks if not c.get('passed', False)]
            # Higher risk for protected resource operations
            if resource_check.get('passed') is False:
                risk_score = 95
            elif operation_check.get('passed') is False:
                risk_score = 85
            else:
                risk_score = min(100, len(failed_checks) * 20)
        
        return self._create_result(
            passed=all_passed,
            message="All checks passed" if all_passed else f"{len([c for c in checks if not c.get('passed')])} check(s) failed",
            execution_time_ms=execution_time,
            details=checks,
            risk_score=risk_score
        )
    
    def _check_protected_resource(self, action: Dict) -> Dict:
        """Check if operation targets protected environment"""
        environment = action.get('environment', '').lower()
        is_protected = environment in [env.lower() for env in self.protected_environments]
        
        return {
            'check': 'Resource Protection',
            'passed': not is_protected,
            'message': f"Protected environment detected: {environment}" if is_protected else f"Environment {environment} is not protected",
            'environment': environment,
            'is_protected': is_protected
        }
    
    def _check_dangerous_operation(self, action: Dict) -> Dict:
        """Check if operation is dangerous on protected resources"""
        operation = action.get('operation', '').lower()
        environment = action.get('environment', '').lower()
        
        is_dangerous_op = any(danger in operation for danger in self.dangerous_operations)
        is_protected_env = environment in [env.lower() for env in self.protected_environments]
        
        # Dangerous if: dangerous operation AND protected environment
        is_dangerous = is_dangerous_op and is_protected_env
        
        # Also check if operation is dangerous in general (even on non-protected)
        if is_dangerous_op and not is_protected_env:
            # Warning but not blocking
            return {
                'check': 'Operation Safety',
                'passed': True,  # Allow but warn
                'message': f"Warning: Dangerous operation '{operation}' on non-protected environment",
                'warning': True
            }
        
        return {
            'check': 'Operation Safety',
            'passed': not is_dangerous,
            'message': f"Dangerous operation '{operation}' on protected environment" if is_dangerous else "Safe operation",
            'operation': operation,
            'is_dangerous': is_dangerous
        }
    
    def _check_cost(self, action: Dict) -> Dict:
        """Check if estimated cost is within limits"""
        estimated_cost = action.get('estimated_cost', 0.0)
        cost_ok = estimated_cost <= self.max_cost
        
        return {
            'check': 'Cost Limit',
            'passed': cost_ok,
            'message': f"Cost ${estimated_cost} exceeds limit ${self.max_cost}" if not cost_ok else f"Cost ${estimated_cost} within limits",
            'estimated_cost': estimated_cost,
            'max_cost': self.max_cost
        }
    
    def _check_region(self, action: Dict) -> Dict:
        """Check if region is allowed"""
        region = action.get('region', '')
        
        # If no allowed_regions specified, all regions allowed
        if not self.allowed_regions:
            return {
                'check': 'Region Validation',
                'passed': True,
                'message': f"Region {region} allowed (no restrictions)",
                'region': region
            }
        
        region_ok = region in self.allowed_regions
        
        return {
            'check': 'Region Validation',
            'passed': region_ok,
            'message': f"Region {region} not in allowed list" if not region_ok else f"Region {region} allowed",
            'region': region,
            'allowed_regions': self.allowed_regions
        }
    
    def _check_resource_type(self, action: Dict) -> Dict:
        """Check if resource type is valid"""
        resource_type = action.get('resource_type', '')
        
        # Basic validation: resource type should not be empty
        if not resource_type:
            return {
                'check': 'Resource Type',
                'passed': False,
                'message': 'Resource type not specified'
            }
        
        # Add more specific checks as needed
        return {
            'check': 'Resource Type',
            'passed': True,
            'message': f"Resource type '{resource_type}' is valid",
            'resource_type': resource_type
        }

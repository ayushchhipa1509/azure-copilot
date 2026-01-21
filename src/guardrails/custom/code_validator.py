"""
Code Validator
Validates generated code before execution
"""
import re
import time
from typing import Dict, Any, List
from ..base import BaseGuardrail, GuardrailResult


class CodeValidator(BaseGuardrail):
    """Validates code structure and patterns"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.allowed_imports = self.config.get('allowed_imports', [
            'src.services.azure.resources',
            'json',
            'datetime'
        ])
        self.blocked_imports = self.config.get('blocked_imports', [
            'os',
            'subprocess',
            'sys',
            'socket',
            'urllib',
            'requests',
            'pickle',
            'marshal'
        ])
        self.max_code_size = self.config.get('max_code_size', 50000)  # 50KB
    
    async def validate(self, action: Dict[str, Any]) -> GuardrailResult:
        """
        Validate code structure and patterns
        
        Args:
            action: Dictionary with 'code' key
        
        Returns:
            GuardrailResult
        """
        start_time = time.time()
        
        code = action.get('code', '')
        if not code:
            execution_time = (time.time() - start_time) * 1000
            return self._create_result(
                passed=False,
                message="No code provided",
                execution_time_ms=execution_time,
                risk_score=100
            )
        
        checks = []
        
        # 1. Code size check
        size_check = self._check_code_size(code)
        checks.append(size_check)
        
        # 2. Function signature check
        signature_check = self._check_function_signature(code)
        checks.append(signature_check)
        
        # 3. Import check
        import_check = self._check_imports(code)
        checks.append(import_check)
        
        # 4. Dangerous pattern check
        pattern_check = self._check_dangerous_patterns(code)
        checks.append(pattern_check)
        
        # Aggregate results
        all_passed = all(c.get('passed', False) for c in checks)
        execution_time = (time.time() - start_time) * 1000
        
        # Calculate risk score
        risk_score = 0
        if not all_passed:
            failed_checks = [c for c in checks if not c.get('passed', False)]
            # High risk for dangerous patterns
            if pattern_check.get('passed') is False:
                risk_score = 95
            elif import_check.get('passed') is False:
                risk_score = 85
            else:
                risk_score = min(100, len(failed_checks) * 25)
        
        return self._create_result(
            passed=all_passed,
            message="Code validation passed" if all_passed else f"{len([c for c in checks if not c.get('passed')])} validation(s) failed",
            execution_time_ms=execution_time,
            details=checks,
            risk_score=risk_score
        )
    
    def _check_code_size(self, code: str) -> Dict:
        """Check if code size is within limits"""
        size = len(code)
        size_ok = size <= self.max_code_size
        
        return {
            'check': 'Code Size',
            'passed': size_ok,
            'message': f"Code size {size} bytes exceeds limit {self.max_code_size}" if not size_ok else f"Code size {size} bytes OK",
            'size': size,
            'max_size': self.max_code_size
        }
    
    def _check_function_signature(self, code: str) -> Dict:
        """Check if code has correct function signature"""
        # Must have execute_operation function
        has_function = 'def execute_operation' in code
        
        if not has_function:
            return {
                'check': 'Function Signature',
                'passed': False,
                'message': 'Missing execute_operation function'
            }
        
        # Check if function has correct parameters
        pattern = r'def execute_operation\s*\([^)]*\)'
        match = re.search(pattern, code)
        
        if match:
            return {
                'check': 'Function Signature',
                'passed': True,
                'message': 'Function signature is valid',
                'signature': match.group(0)
            }
        else:
            return {
                'check': 'Function Signature',
                'passed': False,
                'message': 'Invalid function signature'
            }
    
    def _check_imports(self, code: str) -> Dict:
        """Check for blocked imports"""
        blocked_found = []
        allowed_found = []
        
        # Find all import statements
        import_pattern = r'(?:^|\n)\s*(?:import|from)\s+(\w+)'
        imports = re.findall(import_pattern, code, re.MULTILINE)
        
        for imp in imports:
            # Check if blocked
            if any(blocked in imp for blocked in self.blocked_imports):
                blocked_found.append(imp)
            # Check if allowed
            elif any(allowed in imp for allowed in self.allowed_imports):
                allowed_found.append(imp)
        
        if blocked_found:
            return {
                'check': 'Import Validation',
                'passed': False,
                'message': f"Blocked imports found: {', '.join(blocked_found)}",
                'blocked_imports': blocked_found
            }
        
        return {
            'check': 'Import Validation',
            'passed': True,
            'message': f"Imports OK (found: {', '.join(allowed_found) if allowed_found else 'none'})",
            'allowed_imports': allowed_found
        }
    
    def _check_dangerous_patterns(self, code: str) -> Dict:
        """Check for dangerous code patterns"""
        dangerous_patterns = [
            (r'os\.system\s*\(', 'os.system() call'),
            (r'subprocess\.', 'subprocess usage'),
            (r'__import__\s*\(', '__import__() call'),
            (r'eval\s*\(', 'eval() call'),
            (r'exec\s*\(', 'exec() call'),
            (r'compile\s*\(', 'compile() call'),
            (r'open\s*\([^)]*[\'"]w', 'file write operation'),
            (r'socket\.', 'socket usage'),
            (r'urllib\.', 'urllib usage'),
            (r'requests\.', 'requests usage'),
            (r'pickle\.', 'pickle usage'),
        ]
        
        found_patterns = []
        for pattern, description in dangerous_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                found_patterns.append(description)
        
        if found_patterns:
            return {
                'check': 'Dangerous Patterns',
                'passed': False,
                'message': f"Dangerous patterns found: {', '.join(found_patterns)}",
                'patterns': found_patterns
            }
        
        return {
            'check': 'Dangerous Patterns',
            'passed': True,
            'message': 'No dangerous patterns detected'
        }

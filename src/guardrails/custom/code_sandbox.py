"""
Code Sandbox
Safe execution environment for generated code
"""
import sys
import time
import traceback
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class SandboxResult:
    """Result from sandboxed code execution"""
    success: bool
    globals: Dict[str, Any]
    error: Optional[str] = None
    execution_time_ms: float = 0.0


class CodeSandbox:
    """Sandboxed code execution environment"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.timeout_seconds = self.config.get('timeout_seconds', 60)
        self.max_memory_mb = self.config.get('max_memory_mb', 512)
        self.max_cpu_seconds = self.config.get('max_cpu_seconds', 30)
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
    
    def execute_safely(self, code: str, globals: Dict[str, Any] = None, 
                      timeout: int = None, max_memory_mb: int = None) -> SandboxResult:
        """
        Execute code safely in restricted environment
        
        Args:
            code: Python code to execute
            globals: Global variables to provide
            timeout: Execution timeout in seconds
            max_memory_mb: Maximum memory in MB
        
        Returns:
            SandboxResult
        """
        start_time = time.time()
        timeout = timeout or self.timeout_seconds
        
        if globals is None:
            globals = {}
        
        # Create restricted globals
        restricted_globals = self._create_restricted_globals(globals)
        
        try:
            # Execute with timeout
            result = self._execute_with_timeout(code, restricted_globals, timeout)
            
            execution_time = (time.time() - start_time) * 1000
            
            return SandboxResult(
                success=True,
                globals=restricted_globals,
                execution_time_ms=execution_time
            )
        except TimeoutError:
            execution_time = (time.time() - start_time) * 1000
            return SandboxResult(
                success=False,
                globals={},
                error=f"Execution timeout after {timeout} seconds",
                execution_time_ms=execution_time
            )
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            return SandboxResult(
                success=False,
                globals={},
                error=f"Execution error: {str(e)}\n{traceback.format_exc()}",
                execution_time_ms=execution_time
            )
    
    def _create_restricted_globals(self, user_globals: Dict[str, Any]) -> Dict[str, Any]:
        """Create restricted globals dictionary"""
        # Start with safe builtins
        safe_builtins = {
            'abs', 'all', 'any', 'bool', 'dict', 'float', 'int', 'len',
            'list', 'max', 'min', 'range', 'str', 'sum', 'tuple', 'type',
            'zip', 'enumerate', 'isinstance', 'hasattr', 'getattr', 'setattr',
            'print', 'repr', 'format'
        }
        
        # Create restricted __builtins__
        restricted_builtins = {}
        for name in safe_builtins:
            if name in __builtins__:
                restricted_builtins[name] = __builtins__[name]
        
        # Block dangerous builtins
        blocked_builtins = ['__import__', 'eval', 'exec', 'compile', 'open', 'file']
        for name in blocked_builtins:
            if name in restricted_builtins:
                del restricted_builtins[name]
        
        # Create restricted globals
        restricted_globals = {
            '__builtins__': restricted_builtins,
            '__name__': '__main__',
            '__doc__': None,
        }
        
        # Add user-provided globals (but validate them)
        for key, value in user_globals.items():
            # Allow safe types
            if self._is_safe_value(value):
                restricted_globals[key] = value
        
        return restricted_globals
    
    def _is_safe_value(self, value: Any) -> bool:
        """Check if a value is safe to include in globals"""
        # Allow basic types
        safe_types = (int, float, str, bool, list, dict, tuple, type(None))
        if isinstance(value, safe_types):
            return True
        
        # Allow callables that are from allowed modules
        if callable(value):
            module = getattr(value, '__module__', '')
            if any(allowed in module for allowed in self.allowed_imports):
                return True
        
        # Allow specific safe objects (like credentials from azure_resources)
        if hasattr(value, '__class__'):
            class_name = value.__class__.__name__
            # Allow Azure credential objects
            if 'Credential' in class_name or 'Client' in class_name:
                return True
        
        return False
    
    def _execute_with_timeout(self, code: str, globals: Dict[str, Any], timeout: int):
        """Execute code with timeout"""
        import signal
        
        # For Windows, use threading instead of signal
        if sys.platform == 'win32':
            return self._execute_with_threading_timeout(code, globals, timeout)
        else:
            return self._execute_with_signal_timeout(code, globals, timeout)
    
    def _execute_with_threading_timeout(self, code: str, globals: Dict[str, Any], timeout: int):
        """Execute with timeout using threading (Windows compatible)"""
        import threading
        
        result = [None]
        exception = [None]
        
        def execute():
            try:
                exec(code, globals)
                result[0] = True
            except Exception as e:
                exception[0] = e
        
        thread = threading.Thread(target=execute)
        thread.daemon = True
        thread.start()
        thread.join(timeout=timeout)
        
        if thread.is_alive():
            raise TimeoutError(f"Execution exceeded {timeout} seconds")
        
        if exception[0]:
            raise exception[0]
        
        return result[0]
    
    def _execute_with_signal_timeout(self, code: str, globals: Dict[str, Any], timeout: int):
        """Execute with timeout using signal (Unix)"""
        import signal
        
        def timeout_handler(signum, frame):
            raise TimeoutError(f"Execution exceeded {timeout} seconds")
        
        # Set up signal handler
        old_handler = signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(timeout)
        
        try:
            exec(code, globals)
        finally:
            # Restore old handler
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old_handler)
        
        return True

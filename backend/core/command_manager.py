import asyncio
import os
import re
import shlex
import subprocess
import uuid
import threading
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Whitelist of allowed commands (patterns that are safe to execute)
SAFE_COMMAND_PATTERNS = [
    # File operations
    r'^dir\b', r'^ls\b', r'^mkdir\b', r'^rmdir\b', r'^rm\b', r'^del\b',
    r'^copy\b', r'^move\b', r'^type\b', r'^cat\b', r'^head\b', r'^tail\b',
    r'^wc\b', r'^find\b', r'^grep\b', r'^sort\b', r'^uniq\b',
    # Navigation
    r'^cd\b', r'^pwd\b', r'^pushd\b', r'^popd\b',
    # Python/Programming
    r'^python3?\b', r'^python3?\.exe\b', r'^pip\b', r'^pip3\b', r'^uv\b',
    r'^node\b', r'^npm\b', r'^git\b', r'^curl\b', r'^wget\b',
    # System info
    r'^echo\b', r'^hostname\b', r'^whoami\b', r'^ver\b', r'^systeminfo\b',
    r'^tasklist\b', r'^netstat\b', r'^ipconfig\b', r'^ping\b',
    # Process
    r'^taskkill\b', r'^kill\b', r'^ps\b', r'^top\b', r'^htop\b',
    # Development
    r'^code\b', r'^code\.exe\b', r'^code-insiders\b',
    r'^code-exploration\b', r'^cursor\b', r'^windbg\b',
    # Disk operations
    r'^chkdsk\b', r'^sfc\b', r'^dism\b',
    # Open/Viewer commands
    r'^start\b', r'^explorer\b',
]

# Commands that are BLOCKED entirely (never execute)
BLOCKED_COMMANDS = [
    'format', 'del /f /s /q', 'rm -rf /', 'del /s /q', 'rd /s /q',
    'Invoke-Expression', 'iex ', 'powershell', 'cmd /c', 'cmd.exe',
    'mshta', 'cscript', 'wscript', 'msbuild', 'regsvr32', 'rundll32',
    'certutil', 'bitsadmin', 'cmstp', 'ftp', 'tftp', 'tcp',
]


class CommandManager:
    """Stores model-requested commands until the user explicitly approves them."""

    _pending: Dict[str, Dict[str, str]] = {}
    _claim_lock = threading.Lock()
    timeout_seconds = int(os.getenv("PRIVATE_AGENT_COMMAND_TIMEOUT", "20"))

    @classmethod
    def create_pending(
        cls,
        command: str,
        reason: str = "",
        conversation_context: str = "",
        draft_logs: str = "",
        model_id: str = "",
        raw_response: str = ""
    ) -> Dict[str, str]:
        command_id = str(uuid.uuid4())
        item = {
            "id": command_id,
            "command": command,
            "reason": reason or "The model requested terminal access.",
            "status": "pending",
            "created_at": datetime.now().isoformat(),
        }
        if conversation_context:
            item["conversation_context"] = conversation_context
        if draft_logs:
            item["draft_logs"] = draft_logs
        if model_id:
            item["model_id"] = model_id
        if raw_response:
            item["raw_response"] = raw_response
            
        with cls._claim_lock:
            cls._pending[command_id] = item
        return item

    @classmethod
    def get_pending(cls, command_id: str) -> Optional[Dict[str, str]]:
        item = cls._pending.get(command_id)
        if item and item.get("status") == "pending":
            return item
        return None

    @classmethod
    def reject(cls, command_id: str) -> Dict[str, str]:
        with cls._claim_lock:
            item = cls.get_pending(command_id)
            if not item:
                raise KeyError("Command not found or already handled.")
            item["status"] = "rejected"
            item["handled_at"] = datetime.now().isoformat()
            cls._pending.pop(command_id, None)
        return item

    @classmethod
    async def approve(cls, command_id: str) -> Dict[str, object]:
        # Synchronous claim also covers callers on different event-loop threads.
        # Never reopen an ID after dispatch: cancellation of to_thread cannot stop
        # the underlying process, and a timeout/error cannot prove no side effect.
        with cls._claim_lock:
            item = cls.get_pending(command_id)
            if not item:
                raise KeyError("Command not found or already handled.")
            item['status'] = 'executing'
            item['execution_uncertain'] = True
        try:
            result = await cls.execute(item['command'])
        except BaseException:
            with cls._claim_lock:
                item.update(status='blocked', handled_at=datetime.now().isoformat())
            raise
        with cls._claim_lock:
            uncertain = not result.get('security_rejected') and (
                result.get('timed_out') or result.get('exit_code') != 0)
            item.update(status='blocked' if uncertain else 'rejected' if result.get('security_rejected') else 'approved',
                        execution_uncertain=bool(uncertain), handled_at=datetime.now().isoformat())
            if not uncertain:
                cls._pending.pop(command_id, None)
        return {"command": item, "execution_result": result}

    @classmethod
    def validate_command(cls, command: str) -> Tuple[bool, str]:
        """
        Validate a command for safety.
        Returns (is_safe, reason).
        """
        if not command or not command.strip():
            return False, "Empty command"
        
        command_lower = command.lower().strip()
        
        # Check for blocked commands
        for blocked in BLOCKED_COMMANDS:
            if blocked in command_lower:
                return False, f"Command contains blocked pattern: {blocked}"
        
        # Check against safe patterns
        is_allowed = False
        for pattern in SAFE_COMMAND_PATTERNS:
            if re.match(pattern, command_lower, re.IGNORECASE):
                is_allowed = True
                break
        
        if not is_allowed:
            return False, f"Command not in whitelist of allowed commands"
        
        # Additional checks for dangerous patterns
        dangerous_patterns = [
            r'[;&|`$]',  # Shell metacharacters
            r'>\s*/',    # Output redirection to system paths
            r'<\s*/',    # Input from system paths
            r'\|\s*rm',  # Piping to rm
            r'&&\s*rm',  # Chaining to rm
            r';\s*del',  # Semicolon del
            r'\\\\',     # UNC paths
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return False, f"Command contains dangerous pattern: {pattern}"
        
        return True, "Command is allowed"

    @classmethod
    async def execute(cls, command: str) -> Dict[str, object]:
        """
        Safely execute a command with validation.
        Uses shell=False with proper argument splitting where possible.
        Falls back to shell=True only for whitelisted commands that need it.
        """
        if os.getenv('PRIVATE_AGENT_ALLOW_HOST_COMMANDS', '').lower() != 'true':
            return {'command': command, 'exit_code': None, 'stdout': '',
                    'stderr': 'Host commands are disabled. An OS sandbox is not configured. Set PRIVATE_AGENT_ALLOW_HOST_COMMANDS=true only for explicitly approved host execution.',
                    'timed_out': False, 'security_rejected': True}
        # Validation is only a supplemental check, not an OS sandbox.
        is_safe, reason = cls.validate_command(command)
        if not is_safe:
            return {
                "command": command,
                "exit_code": None,
                "stdout": "",
                "stderr": f"Command rejected by security check: {reason}",
                "timed_out": False,
                "security_rejected": True,
            }
        
        def _run() -> subprocess.CompletedProcess:
            # For simple commands without special shell features, use shell=False
            # Split command safely for Windows
            try:
                # Try to parse as a safe command with arguments
                args = shlex.split(command, posix=False)
                if args and cls._is_safe_for_no_shell(args):
                    return subprocess.run(
                        args,
                        shell=False,
                        capture_output=True,
                        text=True,
                        timeout=cls.timeout_seconds,
                    )
            except (ValueError, OSError):
                pass  # Fall back to shell=True for complex commands
            
            # For commands needing shell features (redirection, etc.)
            # We still use shell=True but with an environment that inherits critical Windows variables
            # to allow desktop path expansion, local package execution, and GUI launchers.
            restricted_env = {
                'PATH': os.environ.get('PATH', ''),
                'TEMP': os.environ.get('TEMP', ''),
                'TMP': os.environ.get('TMP', ''),
                'USERNAME': os.environ.get('USERNAME', ''),
                'USER': os.environ.get('USERNAME', ''),
                'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''),
                'SYSTEMDRIVE': os.environ.get('SYSTEMDRIVE', ''),
                'USERPROFILE': os.environ.get('USERPROFILE', ''),
                'HOMEDRIVE': os.environ.get('HOMEDRIVE', ''),
                'HOMEPATH': os.environ.get('HOMEPATH', ''),
                'APPDATA': os.environ.get('APPDATA', ''),
                'LOCALAPPDATA': os.environ.get('LOCALAPPDATA', ''),
                'COMSPEC': os.environ.get('COMSPEC', ''),
                'PATHEXT': os.environ.get('PATHEXT', ''),
            }
            
            return subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=cls.timeout_seconds,
                env=restricted_env,
            )

        try:
            completed = await asyncio.to_thread(_run)
            return {
                "command": command,
                "exit_code": completed.returncode,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
                "timed_out": False,
                "security_rejected": False,
            }
        except subprocess.TimeoutExpired as exc:
            return {
                "command": command,
                "exit_code": None,
                "stdout": exc.stdout or "",
                "stderr": exc.stderr or f"Command timed out after {cls.timeout_seconds} seconds.",
                "timed_out": True,
                "security_rejected": False,
            }
        except Exception as exc:
            return {
                "command": command,
                "exit_code": None,
                "stdout": "",
                "stderr": f"Command execution failed: {exc}",
                "timed_out": False,
                "security_rejected": False,
            }

    @classmethod
    def _is_safe_for_no_shell(cls, args: List[str]) -> bool:
        """Check if command args are safe to run without shell."""
        if not args:
            return False
        
        cmd = args[0].lower()
        
        # Commands that are definitely safe without shell
        safe_commands = {
            'dir', 'ls', 'mkdir', 'rmdir', 'rm', 'del', 'copy', 'move',
            'cat', 'type', 'head', 'tail', 'wc', 'find', 'grep', 'sort',
            'uniq', 'cd', 'pwd', 'pushd', 'popd', 'echo', 'hostname',
            'whoami', 'ver', 'python', 'python3', 'python3.11', 'python3.13',
            'pip', 'pip3', 'uv', 'node', 'npm', 'git', 'curl', 'wget',
            'code', 'code.exe', 'code-insiders', 'code-exploration',
            'start', 'explorer',
        }
        
        # Check if base command is safe
        cmd_base = cmd.split('.')[0]  # Handle python3.11 etc
        if cmd_base in safe_commands or cmd in safe_commands:
            # Check no args contain dangerous characters
            for arg in args[1:]:
                if any(c in str(arg) for c in ['&', '|', ';', '`', '$', '>', '<']):
                    return False
            return True
        
        return False

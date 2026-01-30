"""
RemoteAgentProxy - Proxy for an agent located in another repository.
Phase 24: Global Ecosystem Orchestration.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from src.agents.base import Agent, AgentConfig
from src.logging_config import get_logger
from src.security.quantum_resilience import get_quantum_manager


class RemoteAgentProxy(Agent):
    """
    Proxy for an agent located in another repository.
    Phase 24: Global Ecosystem Orchestration.
    Phase 145: Quantum-Resilient State Synchronization.
    """

    def __init__(self, config: AgentConfig, repo_path: Path):
        super().__init__(config)
        self.repo_path = repo_path
        self.logger = get_logger(f"RemoteAgentProxy:{config.name}")
        self.quantum_manager = get_quantum_manager()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Executes the agent in the remote repository via CLI with quantum-resilient encryption.
        """
        self.logger.info(f"PHASE 145: Executing remote agent '{self.config.name}' with quantum-resilient sync.")

        # PHASE 145: Encrypt input data before cross-repo transfer
        encrypted_input = self.quantum_manager.encrypt_data(input_data)

        # Command to run the agent in the remote repo
        # We add --encrypted-input flag to signal that the input is quantum-resilient
        cmd = [
            "python",
            "-m",
            "src.agent_orchestrator",
            "--run-single-agent",
            self.config.name,
            "--encrypted-input",
            encrypted_input,
        ]

        try:
            # We use asyncio.create_subprocess_exec for non-blocking execution
            process = await asyncio.create_subprocess_exec(
                *cmd, cwd=str(self.repo_path), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )

            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=self.config.timeout)
            except asyncio.TimeoutError:
                process.terminate()
                await process.wait()
                error_msg = f"Remote agent execution timed out after {self.config.timeout}s"
                self.logger.error(error_msg)
                return {"status": "failure", "error": error_msg}

            if process.returncode == 0:
                try:
                    raw_output = stdout.decode().strip()
                    # Check if output is JSON (standard) or encrypted (Phase 145)
                    try:
                        result_data = json.loads(raw_output)
                    except json.JSONDecodeError:
                        # Attempt quantum decryption
                        self.logger.info("Attempting quantum decryption of remote result...")
                        result_data = self.quantum_manager.decrypt_data(raw_output)

                    # Check if the remote result itself indicates failure
                    if isinstance(result_data, dict) and result_data.get("status") == "failure":
                        error_msg = result_data.get("error", "Remote agent reported failure without error message")
                        self.logger.error(f"Remote agent '{self.config.name}' reported failure: {error_msg}")
                        raise RuntimeError(f"Remote failure: {error_msg}")
                    return result_data
                except Exception as e:
                    error_msg = f"Failed to parse or decrypt remote agent output: {str(e)}"
                    self.logger.error(error_msg)
                    raise RuntimeError(error_msg) from e
            else:
                error_msg = (
                    stderr.decode().strip()
                    or stdout.decode().strip()
                    or f"Remote error (exit code {process.returncode})"
                )
                self.logger.error(f"Remote agent execution failed: {error_msg}")
                raise RuntimeError(f"Subprocess failed: {error_msg}")

        except Exception as e:
            if isinstance(e, RuntimeError):
                raise e
            self.logger.exception(f"Failed to trigger remote agent: {e}")
            raise RuntimeError(f"Remote trigger error: {str(e)}") from e

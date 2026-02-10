from __future__ import annotations

from typing import List, Tuple, Optional

from deepagents.backends.sandbox import BaseSandbox
from agentic_sandbox import SandboxClient
from deepagents.backends.protocol import (
    ExecuteResponse,
    FileUploadResponse,
    FileDownloadResponse,
)

class AgentSandboxBackend(BaseSandbox):
    """
    DeepAgents sandbox backend powered by kubernetes-sigs/agent-sandbox.

    Lifecycle note:
      - Own the SandboxClient lifecycle outside this class (recommended).
      - Create SandboxClient with `with SandboxClient(...) as sbx: ...`
    """

    def __init__(self, sbx: SandboxClient):
        super().__init__()
        self._sbx = sbx

    @property
    def id(self) -> str:
        # Prefer the real sandbox name if available; fall back to claim name
        return getattr(self._sbx, "claim_name", "agent-sandbox")

    def execute(self, command: str) -> ExecuteResponse:
        print("Executing command: {}".format(command))
        res = self._sbx.run(command)

        # SDK returns an ExecutionResult-like object; stdout is documented in examples.
        stdout = getattr(res, "stdout", "") or ""
        stderr = getattr(res, "stderr", "") or ""
        exit_code = getattr(res, "exit_code", None)
        truncated = getattr(res, "truncated", False)
        print("STDOUT: {}".format(stdout))
        print("STDERR: {}".format(stderr))

        return ExecuteResponse(
            output=stdout + stderr,
            exit_code=exit_code,
            truncated=truncated,
        )

    def upload_files(self, files: List[Tuple[str, bytes]]) -> List[FileUploadResponse]:
        responses: List[FileUploadResponse] = []
        for path, content in files:
            try:
                # Agent Sandbox SDK supports file I/O on the sandbox filesystem.
                self._sbx.write(path, content)
                responses.append(FileUploadResponse(path=path, error=None))
            except Exception as e:
                responses.append(FileUploadResponse(path=path, error=_err_code(e)))
        return responses

    def download_files(self, paths: List[str]) -> List[FileDownloadResponse]:
        responses: List[FileDownloadResponse] = []
        for path in paths:
            try:
                content = self._sbx.read(path)
                responses.append(FileDownloadResponse(path=path, content=content, error=None))
            except Exception as e:
                responses.append(FileDownloadResponse(path=path, content=None, error=_err_code(e)))
        return responses


def create_sandbox_tool(backend: AgentSandboxBackend):
    """Create a sandbox tool from the backend."""
    from langchain_core.tools import tool

    @tool
    def sandbox_execute(command: str) -> str:
        """Execute a command in the sandbox environment.

        Args:
            command: The command to execute in the sandbox

        Returns:
            The output from executing the command
        """
        result = backend.execute(command)
        return result.output

    return sandbox_execute

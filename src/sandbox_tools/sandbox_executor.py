from __future__ import annotations
import shlex
from typing import List, Tuple
import os
from deepagents.backends.sandbox import BaseSandbox
from agentic_sandbox import SandboxClient
from deepagents.backends.protocol import (
    ExecuteResponse,
    FileUploadResponse,
    FileDownloadResponse,
)


def _err_code(e: Exception) -> str:
    msg = str(e).lower()
    if "not found" in msg or "no such file" in msg:
        return "file_not_found"
    if "permission denied" in msg:
        return "permission_denied"
    if "is a directory" in msg:
        return "is_directory"
    if "invalid" in msg:
        return "invalid_path"
    return "file_not_found"

class AgentSandboxBackend(BaseSandbox):
    """DeepAgents sandbox backend using kubernetes-sigs/agent-sandbox SandboxClient."""

    def __init__(self, sbx: SandboxClient):
        super().__init__()
        self._sbx = sbx

    @property
    def id(self) -> str:
        # Prefer claim_name/sandbox_name if present
        return getattr(self._sbx, "claim_name", None) or getattr(self._sbx, "sandbox_name", None) or "agent-sandbox"

    def execute(self, command: str) -> ExecuteResponse:
        # Run via shell so `cd`, pipes, &&, env expansion, etc work consistently.
        print("Executing command: {}".format(command))
        wrapped = f"sh -lc {shlex.quote(command)}"

        res = self._sbx.run(wrapped)  # returns stdout/stderr/exit_code :contentReference[oaicite:5]{index=5}
        stdout = (getattr(res, "stdout", "") or "").rstrip("\n")
        stderr = (getattr(res, "stderr", "") or "").rstrip("\n")

        combined = stdout
        if stderr:
            combined = combined + ("\n" if combined else "") + stderr

        return ExecuteResponse(
            output=combined,
            exit_code=getattr(res, "exit_code", None),
            truncated=getattr(res, "truncated", False),
        )

    def upload_files(self, files: List[Tuple[str, bytes]]) -> List[FileUploadResponse]:
        responses: List[FileUploadResponse] = []
        print("Writing {} files".format(len(files)))
        for path, content in files:
            try:
                if not path.startswith("/"):
                    raise ValueError("upload_files expects absolute paths like /src/main.py")

                # Ensure parent dir exists
                parent = os.path.dirname(path)
                if parent and parent != "/":
                    self.execute(f"mkdir -p {shlex.quote(parent)}")

                # Native upload (bytes or str supported) :contentReference[oaicite:6]{index=6}
                self._sbx.write(path, content)
                responses.append(FileUploadResponse(path=path, error=None))

            except Exception as e:
                responses.append(FileUploadResponse(path=path, error=_err_code(e)))

        return responses

    def download_files(self, paths: List[str]) -> List[FileDownloadResponse]:
        responses: List[FileDownloadResponse] = []
        print("Reading {} files".format(len(paths)))
        for path in paths:
            try:
                if not path.startswith("/"):
                    raise ValueError("download_files expects absolute paths like /tmp/out.txt")

                content = self._sbx.read(path)  # returns bytes :contentReference[oaicite:7]{index=7}
                responses.append(FileDownloadResponse(path=path, content=content, error=None))

            except Exception as e:
                responses.append(FileDownloadResponse(path=path, content=None, error=_err_code(e)))

        return responses
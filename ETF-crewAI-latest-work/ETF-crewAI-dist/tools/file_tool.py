"""
File I/O tool for reading and writing files.

Provides agents with controlled file system access within the
project's output directory.
"""

from __future__ import annotations

from typing import Type

from pydantic import BaseModel, Field

from tools.base_tool import ProjectBaseTool
from config import OUTPUT_DIR


class FileReadInput(BaseModel):
    """Schema for file read input."""

    file_path: str = Field(..., description="Relative path to the file within the output directory")


class FileWriteInput(BaseModel):
    """Schema for file write input."""

    file_path: str = Field(..., description="Relative path for the file (within the output directory)")
    content: str = Field(..., description="Content to write to the file")


class FileReadTool(ProjectBaseTool):
    """Read a file from the project output directory."""

    name: str = "file_read"
    description: str = (
        "Read the contents of a file from the output directory. "
        "Provide the relative file path."
    )
    args_schema: Type[BaseModel] = FileReadInput

    def _run(self, file_path: str) -> str:
        try:
            full_path = OUTPUT_DIR / file_path
            if not full_path.exists():
                return f"数据获取失败，错误信息: 文件不存在: {full_path}。请基于你的内置知识库继续分析。"
            return full_path.read_text(encoding="utf-8")
        except Exception as exc:
            return f"数据获取失败，错误信息: {str(exc)}。请基于你的内置知识库继续分析。"


class FileWriteTool(ProjectBaseTool):
    """Write content to a file in the project output directory."""

    name: str = "file_write"
    description: str = (
        "Write content to a file in the output directory. "
        "Provide the relative file path and the content to write."
    )
    args_schema: Type[BaseModel] = FileWriteInput

    def _run(self, file_path: str, content: str) -> str:
        try:
            full_path = OUTPUT_DIR / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content, encoding="utf-8")
            return f"Successfully wrote {len(content)} characters to {full_path}"
        except Exception as exc:
            return f"数据获取失败，错误信息: {str(exc)}。请基于你的内置知识库继续分析。"

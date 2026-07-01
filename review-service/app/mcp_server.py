from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from app.mcp_tools.tools import ReviewToolClient

mcp = FastMCP("ai-code-review-tools")
tools = ReviewToolClient()


@mcp.tool()
async def get_diff(review_run_id: str) -> str:
    """Return the unified diff for a review run."""
    return await tools.get_diff(review_run_id)


@mcp.tool()
async def get_file_content(review_run_id: str, path: str, ref: str = "head") -> str:
    """Return repository file content at the PR head or base SHA."""
    return await tools.get_file_content(review_run_id, path, ref)


@mcp.tool()
async def get_file_history(review_run_id: str, path: str) -> object:
    """Return recent commits touching a file."""
    return await tools.get_file_history(review_run_id, path)


@mcp.tool()
async def run_static_analysis(path: str, content: str) -> object:
    """Run the best available linter or compiler check for the given file."""
    return await tools.run_static_analysis(path, content)


@mcp.tool()
async def search_repo_symbol(review_run_id: str, symbol: str) -> object:
    """Search the repository for a symbol using GitHub code search."""
    return await tools.search_repo_symbol(review_run_id, symbol)


if __name__ == "__main__":
    mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))


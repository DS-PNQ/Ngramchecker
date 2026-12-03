"""Drive the locally installed Lacuna Research MCP server over stdio.

Usage:
  python scripts/lacuna_call.py --list-tools
  python scripts/lacuna_call.py calls.json out_dir/

calls.json is a list of {"name": "<label>", "tool": "<mcp tool>", "args": {...}}.
Each result is written to out_dir/<label>.json. The server is launched with the
same command as .mcp.json (uvx lacuna-research-mcp), so this exercises the exact
MCP the project registers.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Pass the full environment: the SDK default drops HTTPS_PROXY / SSL_CERT_FILE,
# which the server needs behind a proxy.
SERVER = StdioServerParameters(
    command="uvx", args=["lacuna-research-mcp"], env=dict(os.environ)
)


def _payload(result) -> object:
    if getattr(result, "structured_content", None):
        return result.structured_content
    texts = [c.text for c in result.content if getattr(c, "type", "") == "text"]
    joined = "\n".join(texts)
    try:
        return json.loads(joined)
    except json.JSONDecodeError:
        return joined


async def main() -> None:
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            if sys.argv[1] == "--list-tools":
                tools = await session.list_tools()
                for t in tools.tools:
                    print(f"- {t.name}: {(t.description or '').splitlines()[0]}")
                return
            calls = json.loads(Path(sys.argv[1]).read_text())
            out = Path(sys.argv[2])
            out.mkdir(parents=True, exist_ok=True)

            sem = asyncio.Semaphore(4)

            async def run(call):
                async with sem:
                    try:
                        res = await session.call_tool(call["tool"], call.get("args", {}))
                        data = {"error": res.is_error, "result": _payload(res)}
                    except Exception as exc:  # report and keep going
                        data = {"error": True, "result": repr(exc)}
                    (out / f"{call['name']}.json").write_text(json.dumps(data, indent=1))
                    print(("ERR " if data["error"] else "ok  ") + call["name"], flush=True)

            await asyncio.gather(*(run(c) for c in calls))


if __name__ == "__main__":
    asyncio.run(main())

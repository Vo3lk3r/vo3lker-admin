import asyncio

from mcp.client.session import ClientSession
from mcp.transport.stdio import StdioClientTransport


async def main():
    transport = StdioClientTransport("python", ["server.py"])
    async with transport:
        async with ClientSession(transport=transport) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("TOOLS:", [t.name for t in tools.tools])
            ping = await session.call_tool("vo3lkr_ping", {})
            print("PING:", ping)


if __name__ == "__main__":
    asyncio.run(main())

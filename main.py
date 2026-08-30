import asyncio
from scanner import PortalsScanner

async def main():
    scanner = PortalsScanner()
    await scanner.continuous_scan()

if name == "main":
    asyncio.run(main())

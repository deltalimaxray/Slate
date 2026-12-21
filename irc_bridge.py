import asyncio, websockets

IRC_SERVER = "irc.efnet.nl"
IRC_PORT = 6667
NICK = "YOURNAMEHERE"
CHANNEL = "#Computers"

async def relay(ws):
    reader, writer = await asyncio.open_connection(IRC_SERVER, IRC_PORT)
    writer.write(f"NICK {NICK}\r\nUSER {NICK} 0 * :{NICK}\r\n".encode())
    await writer.drain()

    async def irc_to_ws():
        while line := await reader.readline():
            msg = line.decode("utf-8", errors="replace").strip()
            if msg.startswith("PING"):
                writer.write(msg.replace("PING", "PONG").encode() + b"\r\n")
                await writer.drain()
            elif " 001 " in msg:
                writer.write(f"JOIN {CHANNEL}\r\n".encode())
                await writer.drain()
            elif " PRIVMSG " in msg:
                await ws.send(msg)

    async def ws_to_irc():
        async for out in ws:
            writer.write(f"{out}\r\n".encode())
            await writer.drain()

    await asyncio.gather(irc_to_ws(), ws_to_irc())

async def main():
    async with websockets.serve(relay, "127.0.0.1", 8765):
        print(f"IRC Bus active on 127.0.0.1:8765 -> {IRC_SERVER} {CHANNEL}")
        await asyncio.Future()

asyncio.run(main())

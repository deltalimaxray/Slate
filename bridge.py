import asyncio, subprocess, websockets

TSHARK = r"C:\Program Files\Wireshark\tshark.exe"
IFACE = "WiFi"  # Matches "Capturing from WiFi" in your Wireshark window

async def stream_packets(ws):
    cmd = [TSHARK, "-i", IFACE, "-l", "-T", "ek", "-e", "frame.protocols", "-e", "frame.len", "-e", "frame.cap_len", "-e", "ip.src", "-e", "ip.dst", "-e", "eth.trailer"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
    try:
        for line in proc.stdout:
            if '"layers"' in line:
                await ws.send(line.strip())
                await asyncio.sleep(0)
    finally:
        proc.terminate()

async def main():
    async with websockets.serve(stream_packets, "127.0.0.1", 8765):
        print(f"Streaming {IFACE} -> ws://127.0.0.1:8765")
        await asyncio.Future()

asyncio.run(main())

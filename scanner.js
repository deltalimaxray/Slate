/* scanner.js - 2352-Byte Sector Scanner & Live HUD Meter (7-Bit ASCII) */
const SECTOR_BYTES = 2352;

function scanSector(arrayBuffer, sectorIndex, canvasId) {
  const offset = sectorIndex * SECTOR_BYTES;
  if (offset + SECTOR_BYTES > arrayBuffer.byteLength) {
    return "EOF_SECTOR";
  }

  // Read exact 2352-byte sector view (soluble frame)
  const sectorView = new Uint8Array(arrayBuffer, offset, SECTOR_BYTES);

  // Compute simple 8-bit peak level across the 2352 bytes
  let sum = 0;
  for (let i = 0; i < SECTOR_BYTES; i += 4) {
    sum += Math.abs(sectorView[i] - 128);
  }
  const avgLevel = Math.min(100, Math.round((sum / (SECTOR_BYTES / 4)) * 1.5));

  // Paint live level bar on HUD canvas if present
  const canvas = document.getElementById(canvasId);
  if (canvas && canvas.getContext) {
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#111111";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#00ff66";
    ctx.fillRect(0, 0, (canvas.width * avgLevel) / 100, canvas.height);
  }

  return "[SCAN] Sector=" + sectorIndex + " | Bytes=2352 | Level=" + avgLevel + "%";
}

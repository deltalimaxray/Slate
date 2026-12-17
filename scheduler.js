/* scheduler.js - Strict 7-Bit ASCII (0x20-0x7E) Hex Priority Stream Queue */
const DRIVE_PRIORITY = {
  "DRV_A": 0xFF, // Video (Largest payload - highest stream priority)
  "DRV_B": 0xD0, // Audio
  "DRV_C": 0xA0, // Photo Plates
  "DRV_D": 0x70, // HUD Sprites
  "DRV_E": 0x40, // Recursive Scripts
  "DRV_F": 0x20, // Stylesheets
  "DRV_G": 0x10  // HTML Shell (Smallest payload - instant trigger)
};

const streamQueue = [];

function enqueueAsset(drive, fileName) {
  const prio = DRIVE_PRIORITY[drive] || 0x00;
  streamQueue.push({ drive, fileName, prio });
  // Sort descending so highest Hex priority streams first
  streamQueue.sort((a, b) => b.prio - a.prio);
}

function dispatchNext() {
  if (streamQueue.length === 0) return "IDLE";
  const next = streamQueue.shift();
  return "[HEX 0x" + next.prio.toString(16).toUpperCase() + "] " +
         next.drive + ":/" + next.fileName;
}

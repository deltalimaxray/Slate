/* volumes.js - macOS-Style /Volumes Mount Table & Soluble Buffer (7-Bit ASCII) */
const VOLUMES = {
  "/Volumes/DRV_A": { tier: 1, type: "video/mp4",  prio: 0xFF, activeBlob: null },
  "/Volumes/DRV_B": { tier: 2, type: "audio/mp4",  prio: 0xD0, activeBlob: null },
  "/Volumes/DRV_C": { tier: 3, type: "image/jpeg", prio: 0xA0, activeBlob: null },
  "/Volumes/DRV_D": { tier: 4, type: "image/png",  prio: 0x70, activeBlob: null },
  "/Volumes/DRV_E": { tier: 5, type: "text/js",    prio: 0x40, activeBlob: null },
  "/Volumes/DRV_F": { tier: 6, type: "text/css",   prio: 0x20, activeBlob: null },
  "/Volumes/DRV_G": { tier: 7, type: "text/html",  prio: 0x10, activeBlob: null }
};

function dissolveVolume(mountPoint) {
  const vol = VOLUMES[mountPoint];
  if (vol && vol.activeBlob) {
    URL.revokeObjectURL(vol.activeBlob);
    vol.activeBlob = null;
  }
}

function mountReadSlot(driveKey, rawBytes) {
  const mountPoint = "/Volumes/" + driveKey;
  const vol = VOLUMES[mountPoint];
  if (!vol) return "ERR_NO_MOUNT";

  // Dissolve previous allocation before mounting new slice (Soluble Buffer)
  dissolveVolume(mountPoint);

  const byteView = new Uint8Array(rawBytes);
  const blob = new Blob([byteView], { type: vol.type });
  vol.activeBlob = URL.createObjectURL(blob);

  return "[MOUNTED] " + mountPoint + " (" + byteView.byteLength + " bytes)";
}

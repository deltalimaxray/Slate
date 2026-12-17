/* mux.js - Bounded Single-Channel Multiplexor (Strict 7-Bit ASCII) */
const SLATE_MUX = {
  activeChannel: "DRV_G",
  locked: false,
  maxDepth: 1
};

function selectChannel(channelId, slotIndex) {
  if (SLATE_MUX.locked) return "BUSY";
  SLATE_MUX.locked = true;

  // Enforce bounded single-slot retrieval (no overflow)
  const validChannels = ["DRV_A", "DRV_B", "DRV_C", "DRV_D", "DRV_E", "DRV_F", "DRV_G"];
  if (validChannels.indexOf(channelId) === -1) {
    SLATE_MUX.locked = false;
    return "ERR_INVALID_CHANNEL";
  }

  SLATE_MUX.activeChannel = channelId;
  const safeSlot = Math.max(0, Math.min(29, Number(slotIndex) || 0));

  SLATE_MUX.locked = false;
  return "[MUX] Channel=" + channelId + " | Slot=" + safeSlot + " | Depth=1";
}

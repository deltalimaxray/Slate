// 1. Compute 32-bit FNV-1a Route Hash from exact walked path steps ["0,0", "1,0", ...]
function hashWalkedRoute(stepArray) {
  let h = 0x811c9dc5;
  const pathStr = stepArray.join('>');
  for (let i = 0; i !== pathStr.length; i++) {
    h ^= pathStr.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

// 2. XOR-Seal message bytes with route-derived keystream -> Hex-Stream string
function sealMessageWithRoute(plainText, stepArray) {
  const encoder = new TextEncoder();
  const rawBytes = encoder.encode(plainText);
  let state = hashWalkedRoute(stepArray) || 1;
  const hexOut = new Array();

  for (let i = 0; i !== rawBytes.length; i++) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    const keyByte = (state >>> 24) & 0xFF;
    const masked = rawBytes.at(i) ^ keyByte;
    hexOut.push(masked.toString(16).toUpperCase().padStart(2, '0'));
  }
  return {
    routeTag: hashWalkedRoute(stepArray).toString(16).toUpperCase().padStart(8, '0'),
    hexStream: hexOut.join('')
  };
}

// 3. Unlock Hex-Stream only when the player's walked route matches the sealed routeTag
function unlockMessageWithRoute(hexStream, stepArray) {
  const cleanHex = hexStream.replace(/[^0-9A-Fa-f]/g, '');
  const byteLen = Math.floor(cleanHex.length / 2);
  const outBytes = new Uint8Array(byteLen);
  let state = hashWalkedRoute(stepArray) || 1;

  for (let i = 0; i !== byteLen; i++) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    const keyByte = (state >>> 24) & 0xFF;
    const cipherByte = parseInt(cleanHex.slice(i * 2, i * 2 + 2), 16);
    outBytes.set([cipherByte ^ keyByte], i);
  }
  return new TextDecoder().decode(outBytes);
}

/**
 * Generates public/og.png (1200x630) with sharp.
 * Design: obsidian background, brass shield mark, display text.
 * Run: node scripts/gen-og.mjs
 */
import sharp from "sharp";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));

const svg = `
<svg width="1200" height="630" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="glow" cx="72%" cy="6%" r="70%">
      <stop offset="0%" stop-color="#D5B68A" stop-opacity="0.14"/>
      <stop offset="55%" stop-color="#101316" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1200" height="630" fill="#101316"/>
  <rect width="1200" height="630" fill="url(#glow)"/>
  <g transform="translate(92, 96)">
    <path d="M34 0 L64 13 V34 C64 51.5 51 60.5 34 66 C17 60.5 4 51.5 4 34 V13 Z"
          fill="none" stroke="#D5B68A" stroke-width="3.6"/>
    <circle cx="34" cy="27" r="5" fill="#D5B68A"/>
    <path d="M34 32.5 V43" stroke="#D5B68A" stroke-width="4" stroke-linecap="round"/>
  </g>
  <text x="92" y="330" font-family="Georgia, 'Times New Roman', serif" font-size="88" fill="#E7E1D5">Private Agent</text>
  <text x="92" y="392" font-family="Georgia, 'Times New Roman', serif" font-style="italic" font-size="40" fill="#D5B68A">Your AI. Your workspace. Your control.</text>
  <text x="92" y="500" font-family="Consolas, monospace" font-size="22" letter-spacing="4" fill="#93B5AE">LOCAL-FIRST AI WORKSPACE</text>
  <text x="92" y="540" font-family="Consolas, monospace" font-size="18" letter-spacing="1" fill="#6F7876">v2.0-private-agent · Windows · 127.0.0.1:8002</text>
  <line x1="92" y1="440" x2="1108" y2="440" stroke="#E7E1D5" stroke-opacity="0.12"/>
</svg>`;

await sharp(Buffer.from(svg)).png({ compressionLevel: 9 }).toFile(`${root}/public/og.png`);
console.log("og.png written");

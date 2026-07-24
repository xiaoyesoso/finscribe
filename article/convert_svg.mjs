import sharp from "sharp";
import { readFileSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const imgDir = join(__dirname, "images");

const files = [
  { name: "architecture", width: 1800 },
  { name: "compression", width: 1560 },
  { name: "agent_loop", width: 1640 },
];

for (const { name, width } of files) {
  const svgPath = join(imgDir, `${name}.svg`);
  const pngPath = join(imgDir, `${name}.png`);
  const svgBuffer = readFileSync(svgPath);

  // Parse viewBox dimensions from SVG
  const viewBoxMatch = svgBuffer.toString().match(/viewBox="0 0 (\d+) (\d+)"/);
  const vbWidth = viewBoxMatch ? parseInt(viewBoxMatch[1]) : 800;
  const density = Math.round(72 * width / vbWidth);

  await sharp(svgBuffer, { density })
    .png()
    .toFile(pngPath);

  console.log(`[OK] ${name}.png (${width}px wide, density=${density})`);
}

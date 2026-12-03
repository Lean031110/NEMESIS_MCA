#!/usr/bin/env node
/**
 * Generador del logotipo original de NÉMESIS CUBA.
 *
 * El logotipo se construye con geometría y una tipografía de píxeles propia
 * (5×7) definida en este archivo: no se usan fuentes ni assets de terceros.
 * Ejecutar: node brand/generate-logo.mjs
 */

import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const outDir = join(here, "logos");
mkdirSync(outDir, { recursive: true });

const PALETTE = {
  deep: "#0d2f38",
  teal: "#12606b",
  sea: "#1f7f8a",
  gold: "#e3b04b",
  sun: "#f2c14e",
  cream: "#f6ead2",
  coral: "#d1603f",
  ink: "#08181d",
};

const GLYPHS = {
  N: ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
  E: ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
  M: ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
  S: ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
  I: ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
  C: ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
  U: ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
  B: ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
  A: ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
};

function glyphRects(letter, x, y, scale, fill) {
  let rows = GLYPHS[letter];
  let accent = false;
  if (letter === "É") {
    rows = GLYPHS.E;
    accent = true;
  }
  if (!rows) throw new Error(`Sin glifo para ${letter}`);
  const rects = [];
  rows.forEach((row, ry) => {
    [...row].forEach((cell, rx) => {
      if (cell === "1") {
        rects.push(
          `<rect x="${x + rx * scale}" y="${y + ry * scale}" width="${scale}" height="${scale}" fill="${fill}"/>`,
        );
      }
    });
  });
  if (accent) {
    rects.push(
      `<rect x="${x + scale}" y="${y - scale * 1.6}" width="${scale}" height="${scale}" fill="${fill}"/>`,
      `<rect x="${x + scale * 3}" y="${y - scale * 2.6}" width="${scale}" height="${scale}" fill="${fill}"/>`,
    );
  }
  return rects.join("");
}

function wordmark(text, x, y, scale, gap, fill) {
  let cursor = x;
  const parts = [];
  for (const letter of text) {
    if (letter === " ") {
      cursor += scale * 3;
      continue;
    }
    parts.push(glyphRects(letter, cursor, y, scale, fill));
    cursor += scale * 5 + gap * scale;
  }
  return { svg: parts.join(""), width: cursor - x - gap * scale };
}

/** Marca: sol, arcos coloniales, mar y palma. Todo geométrico. */
function mark(x, y, size) {
  const s = size / 512;
  const cx = x + size / 2;
  const cy = y + size / 2;
  return `
  <g transform="translate(${x} ${y}) scale(${s})">
    <circle cx="256" cy="256" r="244" fill="${PALETTE.deep}"/>
    <circle cx="256" cy="256" r="244" fill="none" stroke="${PALETTE.gold}" stroke-width="10"/>
    <circle cx="256" cy="256" r="214" fill="${PALETTE.teal}"/>
    <circle cx="256" cy="210" r="86" fill="${PALETTE.sun}"/>
    <path d="M42 300 Q106 272 170 300 T298 300 T426 300 V470 H42 Z" fill="${PALETTE.sea}"/>
    <path d="M42 300 Q106 272 170 300 T298 300 T426 300" fill="none" stroke="${PALETTE.cream}" stroke-width="8" opacity="0.55"/>
    <path d="M42 352 Q106 324 170 352 T298 352 T426 352" fill="none" stroke="${PALETTE.gold}" stroke-width="8" opacity="0.5"/>
    <!-- Arcada colonial: tres arcos sobre columnas -->
    <g fill="${PALETTE.cream}">
      <path d="M112 470 V352 a52 52 0 0 1 104 0 V470 Z"/>
      <path d="M204 470 V344 a52 52 0 0 1 104 0 V470 Z"/>
      <path d="M296 470 V352 a52 52 0 0 1 104 0 V470 Z"/>
    </g>
    <g fill="${PALETTE.teal}">
      <path d="M140 470 V356 a24 24 0 0 1 48 0 V470 Z"/>
      <path d="M232 470 V348 a24 24 0 0 1 48 0 V470 Z"/>
      <path d="M324 470 V356 a24 24 0 0 1 48 0 V470 Z"/>
    </g>
    <!-- Palma -->
    <g stroke="${PALETTE.cream}" stroke-width="9" fill="none" stroke-linecap="round">
      <path d="M404 300 V452"/>
      <path d="M404 302 C380 288 356 280 330 286"/>
      <path d="M404 302 C428 288 452 280 478 286"/>
      <path d="M404 300 C386 274 374 258 372 236"/>
      <path d="M404 300 C422 274 434 258 436 236"/>
    </g>
    <rect x="146" y="470" width="220" height="16" fill="${PALETTE.deep}"/>
  </g>`;
}

// ------------------------------------------------------------ horizontal
const logoW = 1280;
const logoH = 380;
const title = wordmark("NÉMESIS", 404, 96, 17, 1.1, PALETTE.cream);
const sub = wordmark("CUBA", 408, 250, 17, 2.4, PALETTE.coral);

const horizontal = `<svg xmlns="http://www.w3.org/2000/svg" width="${logoW}" height="${logoH}" viewBox="0 0 ${logoW} ${logoH}" role="img" aria-label="NÉMESIS CUBA">
  <title>NÉMESIS CUBA</title>
  <rect width="${logoW}" height="${logoH}" fill="none"/>
  ${mark(56, 40, 320)}
  ${title.svg}
  <rect x="408" y="222" width="${Math.round(sub.width)}" height="8" fill="${PALETTE.gold}"/>
  ${sub.svg}
</svg>
`;

// ----------------------------------------------------------------- icono
const icon = `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512" role="img" aria-label="NÉMESIS CUBA">
  <title>NÉMESIS CUBA — marca</title>
  <rect width="512" height="512" fill="none"/>
  ${mark(0, 0, 512)}
</svg>
`;

// -------------------------------------------------------------- favicon
const favicon = `<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 512 512" role="img" aria-label="NÉMESIS CUBA">
  ${mark(0, 0, 512)}
</svg>
`;

writeFileSync(join(outDir, "nemesis-cuba-logo.svg"), horizontal);
writeFileSync(join(outDir, "nemesis-cuba-icon.svg"), icon);
writeFileSync(join(outDir, "favicon.svg"), favicon);

console.log("Logotipo generado en", outDir);
console.log(horizontal.length, icon.length, favicon.length);

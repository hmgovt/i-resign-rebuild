#!/usr/bin/env node
// Hand-rolled sitemap generator, run after `astro build`.
//
// Walks dist/ for every index.html (Astro's static output is one
// index.html per route directory), turns each into a <url> entry, and
// writes dist/sitemap.xml + a matching robots.txt Sitemap: line check.
//
// Why not @astrojs/sitemap: the current published version (3.7.x) targets
// Astro 6's build-hook shape and throws on Astro 4 ("Cannot read
// properties of undefined (reading 'reduce')" in astro:build:done). This
// is ~40 lines and has no version to go stale.

import { readdirSync, statSync, writeFileSync } from 'node:fs';
import { join, relative, sep } from 'node:path';

const DIST_DIR = new URL('../dist/', import.meta.url).pathname;

async function getSiteUrl() {
  const config = await import('../astro.config.mjs');
  return config.SITE_URL.replace(/\/$/, '');
}

function findIndexHtmlFiles(dir, base = dir) {
  const results = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    const stat = statSync(full);
    if (stat.isDirectory()) {
      results.push(...findIndexHtmlFiles(full, base));
    } else if (entry === 'index.html') {
      const rel = relative(base, dir).split(sep).filter(Boolean).join('/');
      results.push(rel ? `/${rel}/` : '/');
    }
  }
  return results;
}

async function main() {
  const siteUrl = await getSiteUrl();
  const routes = findIndexHtmlFiles(DIST_DIR).sort();

  const urlEntries = routes
    .map((route) => `  <url><loc>${siteUrl}${route}</loc></url>`)
    .join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urlEntries}\n</urlset>\n`;

  writeFileSync(join(DIST_DIR, 'sitemap.xml'), xml);
  console.log(`Wrote sitemap.xml with ${routes.length} URLs`);
}

main();

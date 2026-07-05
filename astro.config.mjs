import { defineConfig } from 'astro/config';

// Pure static output — no adapter needed. Cloudflare Workers serves the
// `dist/` build output directly as static assets. If server-side features
// (forum, shop) get added later, switch output to 'server'/'hybrid' and
// add @astrojs/cloudflare back in.
//
// Sitemap is hand-rolled in scripts/generate-sitemap.mjs (run as part of
// `npm run build`) rather than via @astrojs/sitemap — the current package
// version targets Astro 6's build hooks and crashes on Astro 4.
//
// IMPORTANT: `site` must be the real, final public URL for canonical tags
// and the sitemap to be correct. Update this once the domain is bought —
// right now it points at the current staging URL, which will go stale as
// soon as the workers.dev subdomain changes.
export const SITE_URL = 'https://i-resign-rebuild.tim-snaith.workers.dev';

export default defineConfig({
  output: 'static',
  site: SITE_URL,
});

import { defineConfig } from 'astro/config';

// Pure static output — no adapter needed. Cloudflare Pages serves the
// `dist/` build output directly. If server-side features (forum, shop)
// get added later, switch output to 'server'/'hybrid' and add
// @astrojs/cloudflare back in.
export default defineConfig({
  output: 'static',
  site: 'https://i-resign.pages.dev',
});

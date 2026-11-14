import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// NOTE: `site` must be replaced with the real production domain before deploy.
// It drives canonical URLs, the sitemap and Open Graph URLs.
export default defineConfig({
  site: 'https://private-agent-website.pages.dev',
  integrations: [sitemap()],
  build: {
    inlineStylesheets: 'auto',
  },
  // Workaround for the Astro/Vite production CSS-drop bug family
  // (styles compiled but never emitted/inlined). A single CSS asset
  // bypasses the broken chunk-merge path entirely.
  vite: {
    build: {
      cssCodeSplit: false,
    },
  },
});

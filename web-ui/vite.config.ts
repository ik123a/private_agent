import { defineConfig, type ProxyOptions } from 'vite';
import react from '@vitejs/plugin-react';

const backendTarget =
  process.env.PRIVATE_AGENT_BACKEND_URL || 'http://127.0.0.1:8002';

function createBackendProxy(): Record<string, ProxyOptions> {
  const shared: ProxyOptions = {
    target: backendTarget,
    changeOrigin: true,
    configure: (proxy) => {
      proxy.on('proxyReq', (proxyReq) => {
        proxyReq.setHeader('origin', backendTarget);
        proxyReq.setHeader('sec-fetch-site', 'same-origin');
      });
    },
  };

  return {
    '/api': shared,
    '/health': shared,
    '/media': shared,
  };
}

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy: createBackendProxy(),
  },
  preview: {
    host: '127.0.0.1',
    port: 4173,
    proxy: createBackendProxy(),
  },
});

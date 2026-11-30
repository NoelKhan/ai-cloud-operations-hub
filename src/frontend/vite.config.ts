import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// In Docker the API is another container, so its address comes from the environment.
const api = process.env.API_PROXY_TARGET || 'http://localhost:4000';

export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // listen on all interfaces, for the dev container
    port: 3000,
    strictPort: true,
    proxy: {
      '/api': { target: api, changeOrigin: true },
      '/graphql': { target: api, changeOrigin: true },
    },
  },
  preview: { port: 3000 },
});

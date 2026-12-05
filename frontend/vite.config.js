import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  // The approver token stays on the server: the dev proxy adds it to requests from
  // the dashboard, so it never reaches browser code, and the agent (which calls the
  // backend directly) cannot approve its own purchases.
  const env = { ...loadEnv(mode, '..', ''), ...process.env };
  const token = (env.APPROVER_TOKEN || '').trim();
  return {
    plugins: [react()],
    server: {
      proxy: {
        '/api': {
          target: env.API_TARGET || 'http://127.0.0.1:8000',
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
          headers: token ? { 'X-Approver-Token': token } : {},
        },
      },
    },
  };
});

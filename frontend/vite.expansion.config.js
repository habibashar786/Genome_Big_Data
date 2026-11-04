// Separate loopback candidate; the existing preview remains on 5184/8094.
import { mergeConfig } from 'vite';
import config from './vite.config.js';
export default mergeConfig(config, {
  server: { host: '127.0.0.1', port: 5186, strictPort: true,
    proxy: Object.fromEntries(['/api', '/health', '/version', '/_review'].map(path => [path, { target: 'http://127.0.0.1:8096', changeOrigin: true }])) },
});

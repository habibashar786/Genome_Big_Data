// Dedicated loopback browser-validation server; normal build/config unchanged.
import { mergeConfig } from 'vite';
import config from './vite.config.js';

export default mergeConfig(config, {
  server: { host: '127.0.0.1', port: 5184, strictPort: true,
    proxy: Object.fromEntries(['/api', '/health', '/version', '/_review', '/docs', '/openapi.json'].map(path => [path, { target: path === '/_review' ? 'http://127.0.0.1:8094' : 'http://127.0.0.1:8000', changeOrigin: true }])) },
  plugins: [{ name: 'review-browser-audit', apply: 'serve',
    transformIndexHtml: () => [{ tag: 'script', attrs: { type: 'module', src: '/src/browserReviewAudit.js' }, injectTo: 'body' }] }],
});

// Dev-server proxy (picked up by react-scripts). Inside Docker the API is another
// container, so the target comes from the environment.
const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function setupProxy(app) {
  const target = process.env.API_PROXY_TARGET || 'http://localhost:4000';
  app.use(['/api', '/graphql'], createProxyMiddleware({ target, changeOrigin: true }));
};

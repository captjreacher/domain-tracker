const { initSentry, initBrowserTelemetry, shutdownTelemetry, initObservability, Sentry } = require('./observability');

module.exports = {
  initSentry,
  initBrowserTelemetry,
  shutdownTelemetry,
  initObservability,
  Sentry,
};

const Sentry = require('@sentry/node');
const { logger } = require('./logger');

let initialized = false;

function coerceSampleRate(value, fallback = 0.1) {
  const parsed = Number.parseFloat(value);
  if (Number.isNaN(parsed)) {
    return fallback;
  }
  return parsed;
}

function initErrorTracking(options = {}) {
  if (initialized) {
    return Sentry;
  }

  const dsn = options.dsn || process.env.SENTRY_DSN;
  if (!dsn) {
    if (process.env.NODE_ENV !== 'test') {
      logger.warn('SENTRY_DSN not provided. Error tracking will be disabled.');
    }
    return Sentry;
  }

  Sentry.init({
    dsn,
    environment: process.env.NODE_ENV || 'development',
    release: options.release || process.env.RELEASE || process.env.COMMIT_SHA,
    serverName: options.serverName || process.env.HOSTNAME,
    tracesSampleRate: options.tracesSampleRate || coerceSampleRate(process.env.SENTRY_TRACES_SAMPLE_RATE, 0.1),
    integrations: options.integrations,
    tunnel: options.tunnel || process.env.SENTRY_TUNNEL,
  });

  Sentry.setTags({
    service: process.env.SERVICE_NAME || 'node-backend',
    region: process.env.DEPLOY_REGION || process.env.AWS_REGION || 'local',
  });

  if (options.extraContext) {
    Sentry.setContext('extra', options.extraContext);
  }

  initialized = true;
  logger.info('Sentry error tracking initialized');

  return Sentry;
}

function getHandlers() {
  if (!initialized) {
    initErrorTracking();
  }

  return {
    requestHandler: Sentry.Handlers.requestHandler(),
    tracingHandler: Sentry.Handlers.tracingHandler(),
    errorHandler: Sentry.Handlers.errorHandler(),
  };
}

module.exports = {
  Sentry,
  initErrorTracking,
  getHandlers,
};

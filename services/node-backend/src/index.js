const { logger, createLogger, getCorrelationId, runWithCorrelationId, correlationContextMiddleware } = require('./logger');
const { startTelemetry, shutdownTelemetry, sdk } = require('./telemetry');
const { initErrorTracking, getHandlers, Sentry } = require('./errorTracking');

async function initializeObservability() {
  initErrorTracking();
  try {
    await startTelemetry();
  } catch (error) {
    logger.error({ err: error }, 'Telemetry initialization failed');
  }
  return {
    logger,
    telemetry: sdk,
    sentry: Sentry,
  };
}

module.exports = {
  logger,
  createLogger,
  getCorrelationId,
  runWithCorrelationId,
  correlationContextMiddleware,
  initializeObservability,
  startTelemetry,
  shutdownTelemetry,
  sdk,
  initErrorTracking,
  getHandlers,
  Sentry,
};

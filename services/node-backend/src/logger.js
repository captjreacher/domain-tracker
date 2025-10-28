const pino = require('pino');
const { AsyncLocalStorage } = require('async_hooks');
const { randomUUID } = require('crypto');

const storage = new AsyncLocalStorage();
const correlationKey = 'correlationId';

function getCorrelationId() {
  const store = storage.getStore();
  return store ? store[correlationKey] : undefined;
}

function runWithCorrelationId(correlationId, fn) {
  const id = correlationId || randomUUID();
  const store = { [correlationKey]: id };
  return storage.run(store, fn);
}

function createLogger() {
  const transport = process.env.NODE_ENV === 'production'
    ? undefined
    : {
        target: 'pino-pretty',
        options: {
          colorize: true,
          translateTime: 'SYS:standard',
          singleLine: false,
        },
      };

  return pino({
    level: process.env.LOG_LEVEL || 'info',
    transport,
    base: {
      service: process.env.SERVICE_NAME || 'node-backend',
      environment: process.env.NODE_ENV || 'development',
    },
    formatters: {
      level(label) {
        return { level: label };
      },
      log(object) {
        return object;
      },
    },
    mixin() {
      const currentCorrelationId = getCorrelationId();
      return currentCorrelationId ? { correlationId: currentCorrelationId } : {};
    },
  });
}

const logger = createLogger();

function correlationContextMiddleware({ headerName = 'x-correlation-id' } = {}) {
  return (req, res, next) => {
    const headerKey = headerName.toLowerCase();
    const incomingRaw = req.headers[headerKey];
    const incomingId = Array.isArray(incomingRaw) ? incomingRaw[0] : incomingRaw;
    runWithCorrelationId(incomingId, () => {
      const correlationId = getCorrelationId();
      res.setHeader(headerName, correlationId);
      next();
    });
  };
}

module.exports = {
  logger,
  createLogger,
  getCorrelationId,
  runWithCorrelationId,
  correlationContextMiddleware,
};

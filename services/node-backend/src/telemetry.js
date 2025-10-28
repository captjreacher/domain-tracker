const { NodeSDK } = require('@opentelemetry/sdk-node');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');
const { OTLPMetricExporter } = require('@opentelemetry/exporter-metrics-otlp-http');
const { Resource } = require('@opentelemetry/resources');
const { SemanticResourceAttributes } = require('@opentelemetry/semantic-conventions');
const { logger } = require('./logger');

const defaultOtlpEndpoint = process.env.OTEL_EXPORTER_OTLP_ENDPOINT || 'http://localhost:4318';

function buildEndpoint(path, explicit) {
  if (explicit) {
    return explicit;
  }
  return `${defaultOtlpEndpoint.replace(/\/$/, '')}${path}`;
}

function buildHeaders() {
  const headerString = process.env.OTEL_EXPORTER_OTLP_HEADERS;
  if (!headerString) {
    return {};
  }
  return headerString.split(',').reduce((acc, pair) => {
    const [key, value] = pair.split('=');
    if (key && value) {
      acc[key.trim()] = decodeURIComponent(value.trim());
    }
    return acc;
  }, {});
}

const resource = new Resource({
  [SemanticResourceAttributes.SERVICE_NAME]: process.env.SERVICE_NAME || 'node-backend',
  [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: process.env.NODE_ENV || 'development',
  [SemanticResourceAttributes.SERVICE_NAMESPACE]: process.env.SERVICE_NAMESPACE || 'domain-tracker',
});

const traceExporter = new OTLPTraceExporter({
  url: buildEndpoint('/v1/traces', process.env.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT),
  headers: buildHeaders(),
});

const metricExporter = new OTLPMetricExporter({
  url: buildEndpoint('/v1/metrics', process.env.OTEL_EXPORTER_OTLP_METRICS_ENDPOINT),
  headers: buildHeaders(),
});

const sdk = new NodeSDK({
  resource,
  traceExporter,
  metricExporter,
  instrumentations: [getNodeAutoInstrumentations()],
});

let started = false;

async function startTelemetry() {
  if (started) {
    return sdk;
  }

  try {
    await sdk.start();
    started = true;
    logger.info('OpenTelemetry SDK started', {
      traceExporter: traceExporter.constructor.name,
      metricExporter: metricExporter.constructor.name,
    });
  } catch (error) {
    logger.error({ err: error }, 'Failed to start OpenTelemetry SDK');
    throw error;
  }

  return sdk;
}

async function shutdownTelemetry() {
  if (!started) {
    return;
  }

  try {
    await sdk.shutdown();
    started = false;
    logger.info('OpenTelemetry SDK shut down');
  } catch (error) {
    logger.error({ err: error }, 'Error shutting down OpenTelemetry SDK');
  }
}

module.exports = {
  sdk,
  startTelemetry,
  shutdownTelemetry,
};

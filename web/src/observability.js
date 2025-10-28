const Sentry = require('@sentry/browser');
const { WebTracerProvider } = require('@opentelemetry/sdk-trace-web');
const { BatchSpanProcessor } = require('@opentelemetry/sdk-trace-base');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');
const { ZoneContextManager } = require('@opentelemetry/context-zone-peer-dep');
const { registerInstrumentations } = require('@opentelemetry/instrumentation');
const { getWebAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-web');
const { Resource } = require('@opentelemetry/resources');
const { SemanticResourceAttributes } = require('@opentelemetry/semantic-conventions');

let sentryInitialized = false;
let provider;
let telemetryStarted = false;

function initSentry(options = {}) {
  if (sentryInitialized) {
    return Sentry;
  }

  const dsn = options.dsn || (typeof window !== 'undefined' && window.__SENTRY_DSN__);
  if (!dsn) {
    if (typeof console !== 'undefined') {
      console.warn('Sentry DSN not provided. Frontend error tracking will remain disabled.');
    }
    return Sentry;
  }

  Sentry.init({
    dsn,
    environment: options.environment || (typeof window !== 'undefined' && window.__APP_ENV__) || 'development',
    release: options.release || (typeof window !== 'undefined' && window.__APP_RELEASE__),
    tracesSampleRate:
      typeof options.tracesSampleRate === 'number'
        ? options.tracesSampleRate
        : Number.parseFloat(
            (typeof window !== 'undefined' && window.__SENTRY_TRACES_SAMPLE_RATE__) || '0.1'
          ),
    integrations: options.integrations || [],
  });

  Sentry.setTags({
    service: options.service || 'web-client',
    region: options.region || (typeof window !== 'undefined' && window.__APP_REGION__) || 'global',
  });

  sentryInitialized = true;
  return Sentry;
}

function buildHeaders(rawHeaders) {
  if (!rawHeaders) {
    return {};
  }
  return Object.entries(rawHeaders).reduce((acc, [key, value]) => {
    if (value !== undefined && value !== null) {
      acc[key] = String(value);
    }
    return acc;
  }, {});
}

function initBrowserTelemetry(options = {}) {
  if (telemetryStarted) {
    return provider;
  }

  const resource = new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: options.serviceName || 'web-client',
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: options.environment || 'development',
  });

  provider = new WebTracerProvider({ resource });

  const exporter = new OTLPTraceExporter({
    url: options.otlpEndpoint || (typeof window !== 'undefined' && window.__OTEL_EXPORTER_OTLP_TRACES_ENDPOINT__) || '/v1/traces',
    headers: buildHeaders(options.headers || (typeof window !== 'undefined' && window.__OTEL_EXPORTER_OTLP_HEADERS__)),
  });

  provider.addSpanProcessor(new BatchSpanProcessor(exporter));

  provider.register({
    contextManager: new ZoneContextManager(),
  });

  registerInstrumentations({
    instrumentations: [
      getWebAutoInstrumentations({
        '@opentelemetry/instrumentation-document-load': { enabled: true },
        '@opentelemetry/instrumentation-fetch': {
          propagateTraceHeaderCorsUrls: options.propagateTraceHeaderCorsUrls || /.*/,
        },
        '@opentelemetry/instrumentation-xml-http-request': {
          propagateTraceHeaderCorsUrls: options.propagateTraceHeaderCorsUrls || /.*/,
        },
      }),
    ],
  });

  telemetryStarted = true;
  return provider;
}

async function shutdownTelemetry() {
  if (provider && telemetryStarted) {
    await provider.shutdown();
    telemetryStarted = false;
  }
}

function initObservability(options = {}) {
  initSentry(options.sentry || {});
  initBrowserTelemetry(options.telemetry || {});
  return {
    sentry: Sentry,
    telemetryProvider: provider,
  };
}

module.exports = {
  initSentry,
  initBrowserTelemetry,
  shutdownTelemetry,
  initObservability,
  Sentry,
};

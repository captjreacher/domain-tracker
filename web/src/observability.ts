import * as Sentry from '@sentry/browser';
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web';
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { ZoneContextManager } from '@opentelemetry/context-zone-peer-dep';
import { registerInstrumentations } from '@opentelemetry/instrumentation';
import { getWebAutoInstrumentations } from '@opentelemetry/auto-instrumentations-web';
import { Resource } from '@opentelemetry/resources';
import { SemanticResourceAttributes } from '@opentelemetry/semantic-conventions';

export type SentryInitOptions = {
  dsn?: string;
  environment?: string;
  release?: string;
  tracesSampleRate?: number;
  integrations?: unknown[];
  service?: string;
  region?: string;
};

export type TelemetryOptions = {
  serviceName?: string;
  environment?: string;
  otlpEndpoint?: string;
  headers?: Record<string, string>;
  propagateTraceHeaderCorsUrls?: RegExp | RegExp[] | string[];
};

export type ObservabilityOptions = {
  sentry?: SentryInitOptions;
  telemetry?: TelemetryOptions;
};

export type ShutdownTelemetry = () => Promise<void>;

export type ObservabilityHandle = {
  sentry: typeof Sentry;
  telemetryProvider: WebTracerProvider | undefined;
};

let sentryInitialized = false;
let provider: WebTracerProvider | undefined;
let telemetryStarted = false;

function initSentry(options: SentryInitOptions = {}): typeof Sentry {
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
        : Number.parseFloat((typeof window !== 'undefined' && window.__SENTRY_TRACES_SAMPLE_RATE__) || '0.1'),
    integrations: options.integrations || [],
  });

  Sentry.setTags({
    service: options.service || 'web-client',
    region: options.region || (typeof window !== 'undefined' && window.__APP_REGION__) || 'global',
  });

  sentryInitialized = true;
  return Sentry;
}

function buildHeaders(rawHeaders?: Record<string, unknown>): Record<string, string> {
  if (!rawHeaders) {
    return {};
  }
  return Object.entries(rawHeaders).reduce<Record<string, string>>((acc, [key, value]) => {
    if (value !== undefined && value !== null) {
      acc[key] = String(value);
    }
    return acc;
  }, {});
}

function initBrowserTelemetry(options: TelemetryOptions = {}): WebTracerProvider | undefined {
  if (telemetryStarted) {
    return provider;
  }

  const resource = new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: options.serviceName || 'web-client',
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: options.environment || 'development',
  });

  provider = new WebTracerProvider({ resource });

  const exporter = new OTLPTraceExporter({
    url:
      options.otlpEndpoint ||
      (typeof window !== 'undefined' && window.__OTEL_EXPORTER_OTLP_TRACES_ENDPOINT__) ||
      '/v1/traces',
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

const shutdownTelemetry: ShutdownTelemetry = async () => {
  if (provider && telemetryStarted) {
    await provider.shutdown();
    telemetryStarted = false;
  }
};

function initObservability(options: ObservabilityOptions = {}): ObservabilityHandle {
  initSentry(options.sentry || {});
  initBrowserTelemetry(options.telemetry || {});
  return {
    sentry: Sentry,
    telemetryProvider: provider,
  };
}

export {
  initSentry,
  initBrowserTelemetry,
  shutdownTelemetry,
  initObservability,
  Sentry,
};

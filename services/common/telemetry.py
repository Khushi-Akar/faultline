import logging
import time

from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.logs import set_logger_provider
from opentelemetry.metrics import get_meter, set_meter_provider
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import set_tracer_provider


def setup_telemetry():
    traces = TracerProvider()
    traces.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    set_tracer_provider(traces)
    HTTPXClientInstrumentor().instrument()  # passes the trace ID to the next service

    logs = LoggerProvider()
    logs.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(logs)
    logging.getLogger("uvicorn").addHandler(LoggingHandler(logger_provider=logs))

    reader = PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=5000)
    set_meter_provider(MeterProvider(metric_readers=[reader]))


def record_requests(app):
    duration = get_meter("faultline").create_histogram(
        "http_request_duration_seconds",
        unit="s",
        explicit_bucket_boundaries_advisory=[0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 7.5, 10, 15],
    )

    @app.middleware("http")
    async def record(request, call_next):
        if request.url.path == "/health":
            return await call_next(request)
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            duration.record(time.perf_counter() - start,
                            {"route": request.url.path, "status": str(status)})
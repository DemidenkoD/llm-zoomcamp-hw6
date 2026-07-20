import os
from typing import Any, Optional

import dlt
from dlt.common.pendulum import pendulum
from dlt.sources.rest_api import RESTAPIConfig, rest_api_resources
from dotenv import load_dotenv


DEFAULT_RECORDS_SQL = """
SELECT
    start_timestamp,
    end_timestamp,
    trace_id,
    span_id,
    parent_span_id,
    span_name,
    message,
    level,
    service_name,
    otel_scope_name,
    deployment_environment,
    kind,
    duration,
    otel_status_code,
    tags
FROM records
LIMIT 100
""".strip()


@dlt.source(name="logfire")
def logfire_source(
    read_token: str = dlt.secrets.value,
    base_url: str = dlt.config.value,
    min_timestamp: Optional[str] = None,
    sql: Optional[str] = None,
    row_limit: int = 100,
) -> Any:
    """Load Logfire observability records via the SQL query API.

    Args:
        read_token: Logfire read token (Bearer). Auto-loaded from secrets or
            ``SOURCES__LOGFIRE__READ_TOKEN`` / ``LOGFIRE_READ_TOKEN`` env vars.
        base_url: Logfire API base URL for your region.
        min_timestamp: Lower bound for ``records.start_timestamp`` (ISO8601).
            Defaults to seven days ago at UTC midnight.
        sql: SQL query to run against Logfire. Defaults to a sample ``records`` query.
        row_limit: Maximum rows returned by the API (max 10_000).

    Example:
        pipeline.run(logfire_source())
        pipeline.run(logfire_source(min_timestamp="2026-07-01T00:00:00Z"))
    """
    if min_timestamp is None:
        min_timestamp = (
            pendulum.now("UTC").subtract(days=7).start_of("day").to_iso8601_string()
        )
    if sql is None:
        sql = DEFAULT_RECORDS_SQL

    config: RESTAPIConfig = {
        "client": {
            "base_url": base_url,
            "headers": {
                "Accept": "application/json",
            },
            "auth": {
                "type": "bearer",
                "token": read_token,
            },
        },
        "resources": [
            {
                "name": "records",
                "write_disposition": "replace",
                "endpoint": {
                    "path": "v2/query",
                    "method": "POST",
                    "json": {
                        "sql": sql,
                        "min_timestamp": min_timestamp,
                        "limit": row_limit,
                    },
                    "data_selector": "data",
                },
            }
        ],
    }

    yield from rest_api_resources(config)


def _configure_credentials_from_env() -> None:
    load_dotenv()
    read_token = os.getenv("LOGFIRE_READ_TOKEN")
    if read_token and not os.getenv("SOURCES__LOGFIRE__READ_TOKEN"):
        os.environ["SOURCES__LOGFIRE__READ_TOKEN"] = read_token


def load_logfire() -> None:
    _configure_credentials_from_env()

    pipeline = dlt.pipeline(
        pipeline_name="logfire",
        destination="duckdb",
        dataset_name="logfire_data",
        dev_mode=True,
        progress="log",
    )

    load_info = pipeline.run(logfire_source().add_limit(1))
    print(load_info)  # noqa: T201


if __name__ == "__main__":
    load_logfire()

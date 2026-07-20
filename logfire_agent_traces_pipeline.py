import os

import dlt
from dlt.sources.rest_api import rest_api_resources
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv(
    "LOGFIRE_BASE_URL",
    "https://logfire-us.pydantic.dev",
)

READ_TOKEN = os.environ["LOGFIRE_READ_TOKEN"]


@dlt.source
def logfire():

    config = {
        "client": {
            "base_url": BASE_URL,
            "headers": {
                "Authorization": f"Bearer {READ_TOKEN}",
                "Accept": "application/json",
            },
        },
        "resources": [
            {
                "name": "records",
                "write_disposition": "replace",
                "endpoint": {
                    "path": "/v2/query",
                    "method": "POST",
                    "json": {
                        "sql": "SELECT * FROM records",
                        # fetch everything from the beginning
                        "min_timestamp": "1970-01-01T00:00:00Z",
                    },
                    "data_selector": "data",
                },
            }
        ],
    }

    yield from rest_api_resources(config)


pipeline = dlt.pipeline(
    pipeline_name="logfire",
    destination="duckdb",
    dataset_name="agent_traces",
)

info = pipeline.run(logfire())

print(info)
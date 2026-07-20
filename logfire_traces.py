import dlt
from dlt.sources.helpers import requests


pipeline = dlt.pipeline(
    pipeline_name="logfire_traces",
    destination="duckdb",
    dataset_name="agent_traces"
)


from dlt.sources.rest_api import rest_api_source


source = rest_api_source({
    "client": {
        "base_url": "https://logfire-us.pydantic.dev/v2/",
        "auth": {"type": "bearer", "token": "YOUR_LOGFIRE_READ_TOKEN"}
    },
    "resources": [
        "traces",
    ]
})


load_info = pipeline.run(source)
print(load_info)
import json
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def post_json(url: str, body: Any) -> tuple[int, Any]:
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    request = Request(
        url, data=data, method="POST", headers={"Content-Type": "application/json"}
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        with error:
            return error.code, json.load(error)

import json
from copy import deepcopy

from sentry_sdk.hub import Hub, _should_send_default_pii
from sentry_sdk.utils import AnnotatedValue
from sentry_sdk._compat import text_type, iteritems

from sentry_sdk._types import TYPE_CHECKING

if TYPE_CHECKING:
    import sentry_sdk

    from typing import Any
    from typing import Dict
    from typing import Optional
    from typing import Union


SENSITIVE_ENV_KEYS = (
    "REMOTE_ADDR",
    "HTTP_X_FORWARDED_FOR",
    "HTTP_SET_COOKIE",
    "HTTP_COOKIE",
    "HTTP_AUTHORIZATION",
    "HTTP_X_API_KEY",
    "HTTP_X_FORWARDED_FOR",
    "HTTP_X_REAL_IP",
)

SENSITIVE_HEADERS = tuple(
    x[len("HTTP_") :] for x in SENSITIVE_ENV_KEYS if x.startswith("HTTP_")
)


def request_body_within_bounds(client, content_length):
    # type: (Optional[sentry_sdk.Client], int) -> bool
    if client is None:
        return False

    bodies = client.options["max_request_body_size"]
    return not (
        bodies == "never"
        or (bodies == "small" and content_length > 10**3)
        or (bodies == "medium" and content_length > 10**4)
    )


class RequestExtractor(object):

    def __init__(self, request):
        """Initialize the request extractor with the given request object."""
        self.request = request

    def extract_into_event(self, event):
        """Extract request data into the given event dictionary."""
        client = Hub.current.client
        content_length = self.content_length()

        request_info = event.setdefault("request", {})
        
        if hasattr(self.request, "method"):
            request_info["method"] = self.request.method
        
        if hasattr(self.request, "url"):
            request_info["url"] = self.request.url
        
        if hasattr(self.request, "headers"):
            request_info["headers"] = _filter_headers(dict(self.request.headers))
        
        if hasattr(self.request, "query_string"):
            request_info["query_string"] = self.request.query_string
        
        if hasattr(self.request, "cookies") and _should_send_default_pii():
            request_info["cookies"] = self.cookies()
        
        if request_body_within_bounds(client, content_length):
            body_info = None
            
            if self.is_json():
                body_info = self.json()
            elif self.form():
                body_info = self.form()
            elif self.files():
                body_info = {"files": self.files()}
            else:
                body_info = self.raw_data()
            
            if body_info is not None:
                request_info["data"] = body_info

    def content_length(self):
        """Return the content length of the request."""
        if hasattr(self.request, "content_length"):
            return self.request.content_length
        if hasattr(self.request, "headers") and "Content-Length" in self.request.headers:
            try:
                return int(self.request.headers["Content-Length"])
            except (ValueError, TypeError):
                pass
        return 0

    def cookies(self):
        """Return the cookies from the request."""
        if hasattr(self.request, "cookies"):
            return dict(self.request.cookies)
        return {}

    def raw_data(self):
        """Return the raw request data."""
        if hasattr(self.request, "data"):
            return text_type(self.request.data)
        if hasattr(self.request, "body"):
            try:
                return text_type(self.request.body)
            except (AttributeError, UnicodeDecodeError):
                pass
        return None

    def form(self):
        """Return form data from the request."""
        if hasattr(self.request, "form"):
            return dict(self.request.form)
        return None

    def parsed_body(self):
        """Return the parsed request body."""
        if self.is_json():
            return self.json()
        return self.form() or self.raw_data()

    def is_json(self):
        """Check if the request content type is JSON."""
        if hasattr(self.request, "content_type"):
            return _is_json_content_type(self.request.content_type)
        if hasattr(self.request, "headers") and "Content-Type" in self.request.headers:
            return _is_json_content_type(self.request.headers["Content-Type"])
        return False

    def json(self):
        """Return parsed JSON data from the request."""
        try:
            if hasattr(self.request, "json"):
                return deepcopy(self.request.json)
            if hasattr(self.request, "data"):
                return json.loads(self.request.data)
            if hasattr(self.request, "body"):
                return json.loads(self.request.body)
        except (ValueError, TypeError, AttributeError):
            pass
        return None

    def files(self):
        """Return files from the request."""
        if hasattr(self.request, "files"):
            files = {}
            for key, file in iteritems(self.request.files):
                if isinstance(file, (list, tuple)):
                    files[key] = [self._file_info(f) for f in file]
                else:
                    files[key] = self._file_info(file)
            return files
        return None

    def size_of_file(self, file):
        """Return the size of a file object."""
        if hasattr(file, "size"):
            return file.size
        if hasattr(file, "tell") and hasattr(file, "seek"):
            pos = file.tell()
            file.seek(0, 2)
            size = file.tell()
            file.seek(pos)
            return size
        return 0

    def env(self):
        """Return environment variables from the request."""
        if hasattr(self.request, "environ"):
            env = {}
            for key, value in iteritems(self.request.environ):
                if isinstance(key, str):
                    env[key] = (
                        value
                        if _should_send_default_pii()
                        or key.upper() not in SENSITIVE_ENV_KEYS
                        else AnnotatedValue.removed_because_over_size_limit()
                    )
            return env
        return None

    def _file_info(self, file):
        """Return information about a single file."""
        info = {"filename": file.filename}
        if _should_send_default_pii():
            info["size"] = self.size_of_file(file)
            info["content_type"] = file.content_type
        return info


def _is_json_content_type(ct):
    # type: (Optional[str]) -> bool
    mt = (ct or "").split(";", 1)[0]
    return (
        mt == "application/json"
        or (mt.startswith("application/"))
        and mt.endswith("+json")
    )


def _filter_headers(headers):
    # type: (Dict[str, str]) -> Dict[str, str]
    if _should_send_default_pii():
        return headers

    return {
        k: (
            v
            if k.upper().replace("-", "_") not in SENSITIVE_HEADERS
            else AnnotatedValue.removed_because_over_size_limit()
        )
        for k, v in iteritems(headers)
    }

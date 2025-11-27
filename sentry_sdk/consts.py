from sentry_sdk._types import TYPE_CHECKING

# up top to prevent circular import due to integration import
DEFAULT_MAX_VALUE_LENGTH = 1024

if TYPE_CHECKING:
    import sentry_sdk

    from typing import Optional
    from typing import Callable
    from typing import Union
    from typing import List
    from typing import Type
    from typing import Dict
    from typing import Any
    from typing import Sequence
    from typing_extensions import TypedDict

    from sentry_sdk.integrations import Integration

    from sentry_sdk._types import (
        BreadcrumbProcessor,
        Event,
        EventProcessor,
        Hint,
        ProfilerMode,
        TracesSampler,
        TransactionProcessor,
        MetricTags,
    )

    # Experiments are feature flags to enable and disable certain unstable SDK
    # functionality. Changing them from the defaults (`None`) in production
    # code is highly discouraged. They are not subject to any stability
    # guarantees such as the ones from semantic versioning.
    Experiments = TypedDict(
        "Experiments",
        {
            "attach_explain_plans": dict[str, Any],
            "max_spans": Optional[int],
            "record_sql_params": Optional[bool],
            # TODO: Remove these 2 profiling related experiments
            "profiles_sample_rate": Optional[float],
            "profiler_mode": Optional[ProfilerMode],
            "otel_powered_performance": Optional[bool],
            "transport_zlib_compression_level": Optional[int],
            "transport_num_pools": Optional[int],
            "enable_metrics": Optional[bool],
            "before_emit_metric": Optional[Callable[[str, MetricTags], bool]],
        },
        total=False,
    )

DEFAULT_QUEUE_SIZE = 100
DEFAULT_MAX_BREADCRUMBS = 100
MATCH_ALL = r".*"

FALSE_VALUES = [
    "false",
    "no",
    "off",
    "n",
    "0",
]


class INSTRUMENTER:
    SENTRY = "sentry"
    OTEL = "otel"


class SPANDATA:
    """
    Additional information describing the type of the span.
    See: https://develop.sentry.dev/sdk/performance/span-data-conventions/
    """

    DB_NAME = "db.name"
    """
    The name of the database being accessed. For commands that switch the database, this should be set to the target database (even if the command fails).
    Example: myDatabase
    """

    DB_USER = "db.user"
    """
    The name of the database user used for connecting to the database.
    See: https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/semantic_conventions/database.md
    Example: my_user
    """

    DB_OPERATION = "db.operation"
    """
    The name of the operation being executed, e.g. the MongoDB command name such as findAndModify, or the SQL keyword.
    See: https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/semantic_conventions/database.md
    Example: findAndModify, HMSET, SELECT
    """

    DB_SYSTEM = "db.system"
    """
    An identifier for the database management system (DBMS) product being used.
    See: https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/semantic_conventions/database.md
    Example: postgresql
    """

    CACHE_HIT = "cache.hit"
    """
    A boolean indicating whether the requested data was found in the cache.
    Example: true
    """

    CACHE_ITEM_SIZE = "cache.item_size"
    """
    The size of the requested data in bytes.
    Example: 58
    """

    HTTP_QUERY = "http.query"
    """
    The Query string present in the URL.
    Example: ?foo=bar&bar=baz
    """

    HTTP_FRAGMENT = "http.fragment"
    """
    The Fragments present in the URL.
    Example: #foo=bar
    """

    HTTP_METHOD = "http.method"
    """
    The HTTP method used.
    Example: GET
    """

    HTTP_STATUS_CODE = "http.response.status_code"
    """
    The HTTP status code as an integer.
    Example: 418
    """

    SERVER_ADDRESS = "server.address"
    """
    Name of the database host.
    Example: example.com
    """

    SERVER_PORT = "server.port"
    """
    Logical server port number
    Example: 80; 8080; 443
    """

    SERVER_SOCKET_ADDRESS = "server.socket.address"
    """
    Physical server IP address or Unix socket address.
    Example: 10.5.3.2
    """

    SERVER_SOCKET_PORT = "server.socket.port"
    """
    Physical server port.
    Recommended: If different than server.port.
    Example: 16456
    """


class OP:
    CACHE_GET_ITEM = "cache.get_item"
    DB = "db"
    DB_REDIS = "db.redis"
    EVENT_DJANGO = "event.django"
    FUNCTION = "function"
    FUNCTION_AWS = "function.aws"
    FUNCTION_GCP = "function.gcp"
    GRAPHQL_EXECUTE = "graphql.execute"
    GRAPHQL_MUTATION = "graphql.mutation"
    GRAPHQL_PARSE = "graphql.parse"
    GRAPHQL_RESOLVE = "graphql.resolve"
    GRAPHQL_SUBSCRIPTION = "graphql.subscription"
    GRAPHQL_QUERY = "graphql.query"
    GRAPHQL_VALIDATE = "graphql.validate"
    GRPC_CLIENT = "grpc.client"
    GRPC_SERVER = "grpc.server"
    HTTP_CLIENT = "http.client"
    HTTP_CLIENT_STREAM = "http.client.stream"
    HTTP_SERVER = "http.server"
    MIDDLEWARE_DJANGO = "middleware.django"
    MIDDLEWARE_STARLETTE = "middleware.starlette"
    MIDDLEWARE_STARLETTE_RECEIVE = "middleware.starlette.receive"
    MIDDLEWARE_STARLETTE_SEND = "middleware.starlette.send"
    MIDDLEWARE_STARLITE = "middleware.starlite"
    MIDDLEWARE_STARLITE_RECEIVE = "middleware.starlite.receive"
    MIDDLEWARE_STARLITE_SEND = "middleware.starlite.send"
    QUEUE_SUBMIT_ARQ = "queue.submit.arq"
    QUEUE_TASK_ARQ = "queue.task.arq"
    QUEUE_SUBMIT_CELERY = "queue.submit.celery"
    QUEUE_TASK_CELERY = "queue.task.celery"
    QUEUE_TASK_RQ = "queue.task.rq"
    QUEUE_SUBMIT_HUEY = "queue.submit.huey"
    QUEUE_TASK_HUEY = "queue.task.huey"
    SUBPROCESS = "subprocess"
    SUBPROCESS_WAIT = "subprocess.wait"
    SUBPROCESS_COMMUNICATE = "subprocess.communicate"
    TEMPLATE_RENDER = "template.render"
    VIEW_RENDER = "view.render"
    VIEW_RESPONSE_RENDER = "view.response.render"
    WEBSOCKET_SERVER = "websocket.server"
    SOCKET_CONNECTION = "socket.connection"
    SOCKET_DNS = "socket.dns"


# This type exists to trick mypy and PyCharm into thinking `init` and `Client`
# take these arguments (even though they take opaque **kwargs)
class ClientConstructor(object):

    def __init__(self, dsn=None, max_breadcrumbs=DEFAULT_MAX_BREADCRUMBS,
        release=None, environment=None, server_name=None, shutdown_timeout=
        2, integrations=[], in_app_include=[], in_app_exclude=[],
        default_integrations=True, dist=None, transport=None,
        transport_queue_size=DEFAULT_QUEUE_SIZE, sample_rate=1.0,
        send_default_pii=False, http_proxy=None, https_proxy=None,
        ignore_errors=[], max_request_body_size='medium', before_send=None,
        before_breadcrumb=None, debug=None, attach_stacktrace=False,
        ca_certs=None, propagate_traces=True, traces_sample_rate=None,
        traces_sampler=None, profiles_sample_rate=None, profiles_sampler=
        None, profiler_mode=None, auto_enabling_integrations=True,
        auto_session_tracking=True, send_client_reports=True, _experiments=
        {}, proxy_headers=None, instrumenter=INSTRUMENTER.SENTRY,
        before_send_transaction=None, project_root=None, enable_tracing=
        None, include_local_variables=True, include_source_context=True,
        trace_propagation_targets=[MATCH_ALL], functions_to_trace=[],
        event_scrubber=None, max_value_length=DEFAULT_MAX_VALUE_LENGTH,
        enable_backpressure_handling=True, error_sampler=None):
        """TODO: Implement this function"""
        self.dsn = dsn
        self.max_breadcrumbs = max_breadcrumbs
        self.release = release
        self.environment = environment
        self.server_name = server_name
        self.shutdown_timeout = shutdown_timeout
        self.integrations = integrations
        self.in_app_include = in_app_include
        self.in_app_exclude = in_app_exclude
        self.default_integrations = default_integrations
        self.dist = dist
        self.transport = transport
        self.transport_queue_size = transport_queue_size
        self.sample_rate = sample_rate
        self.send_default_pii = send_default_pii
        self.http_proxy = http_proxy
        self.https_proxy = https_proxy
        self.ignore_errors = ignore_errors
        self.max_request_body_size = max_request_body_size
        self.before_send = before_send
        self.before_breadcrumb = before_breadcrumb
        self.debug = debug
        self.attach_stacktrace = attach_stacktrace
        self.ca_certs = ca_certs
        self.propagate_traces = propagate_traces
        self.traces_sample_rate = traces_sample_rate
        self.traces_sampler = traces_sampler
        self.profiles_sample_rate = profiles_sample_rate
        self.profiles_sampler = profiles_sampler
        self.profiler_mode = profiler_mode
        self.auto_enabling_integrations = auto_enabling_integrations
        self.auto_session_tracking = auto_session_tracking
        self.send_client_reports = send_client_reports
        self._experiments = _experiments
        self.proxy_headers = proxy_headers
        self.instrumenter = instrumenter
        self.before_send_transaction = before_send_transaction
        self.project_root = project_root
        self.enable_tracing = enable_tracing
        self.include_local_variables = include_local_variables
        self.include_source_context = include_source_context
        self.trace_propagation_targets = trace_propagation_targets
        self.functions_to_trace = functions_to_trace
        self.event_scrubber = event_scrubber
        self.max_value_length = max_value_length
        self.enable_backpressure_handling = enable_backpressure_handling
        self.error_sampler = error_sampler


def _get_default_options():
    # type: () -> Dict[str, Any]
    import inspect

    if hasattr(inspect, "getfullargspec"):
        getargspec = inspect.getfullargspec
    else:
        getargspec = inspect.getargspec  # type: ignore

    a = getargspec(ClientConstructor.__init__)
    defaults = a.defaults or ()
    return dict(zip(a.args[-len(defaults) :], defaults))


DEFAULT_OPTIONS = _get_default_options()
del _get_default_options


VERSION = "1.34.0"

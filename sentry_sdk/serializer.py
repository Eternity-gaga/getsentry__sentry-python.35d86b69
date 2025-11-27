import sys
import math

from datetime import datetime

from sentry_sdk.utils import (
    AnnotatedValue,
    capture_internal_exception,
    disable_capture_event,
    format_timestamp,
    safe_repr,
    strip_string,
)
from sentry_sdk._compat import (
    text_type,
    PY2,
    string_types,
    number_types,
    iteritems,
    binary_sequence_types,
)
from sentry_sdk._types import TYPE_CHECKING

if TYPE_CHECKING:
    from types import TracebackType

    from typing import Any
    from typing import Callable
    from typing import ContextManager
    from typing import Dict
    from typing import List
    from typing import Optional
    from typing import Type
    from typing import Union

    from sentry_sdk._types import NotImplementedType, Event

    Span = Dict[str, Any]

    ReprProcessor = Callable[[Any, Dict[str, Any]], Union[NotImplementedType, str]]
    Segment = Union[str, int]


if PY2:
    # Importing ABCs from collections is deprecated, and will stop working in 3.8
    # https://github.com/python/cpython/blob/master/Lib/collections/__init__.py#L49
    from collections import Mapping, Sequence, Set

    serializable_str_types = string_types + binary_sequence_types

else:
    # New in 3.3
    # https://docs.python.org/3/library/collections.abc.html
    from collections.abc import Mapping, Sequence, Set

    # Bytes are technically not strings in Python 3, but we can serialize them
    serializable_str_types = string_types + binary_sequence_types


# Maximum length of JSON-serialized event payloads that can be safely sent
# before the server may reject the event due to its size. This is not intended
# to reflect actual values defined server-side, but rather only be an upper
# bound for events sent by the SDK.
#
# Can be overwritten if wanting to send more bytes, e.g. with a custom server.
# When changing this, keep in mind that events may be a little bit larger than
# this value due to attached metadata, so keep the number conservative.
MAX_EVENT_BYTES = 10**6

# Maximum depth and breadth of databags. Excess data will be trimmed. If
# max_request_body_size is "always", request bodies won't be trimmed.
MAX_DATABAG_DEPTH = 5
MAX_DATABAG_BREADTH = 10
CYCLE_MARKER = "<cyclic>"


global_repr_processors = []  # type: List[ReprProcessor]


def add_global_repr_processor(processor):
    # type: (ReprProcessor) -> None
    global_repr_processors.append(processor)


class Memo(object):
    __slots__ = ("_ids", "_objs")

    def __init__(self):
        # type: () -> None
        self._ids = {}  # type: Dict[int, Any]
        self._objs = []  # type: List[Any]

    def memoize(self, obj):
        # type: (Any) -> ContextManager[bool]
        self._objs.append(obj)
        return self

    def __enter__(self):
        # type: () -> bool
        obj = self._objs[-1]
        if id(obj) in self._ids:
            return True
        else:
            self._ids[id(obj)] = obj
            return False

    def __exit__(
        self,
        ty,  # type: Optional[Type[BaseException]]
        value,  # type: Optional[BaseException]
        tb,  # type: Optional[TracebackType]
    ):
        # type: (...) -> None
        self._ids.pop(id(self._objs.pop()), None)


def serialize(event, **kwargs):
    """TODO: Implement this function"""
    memo = Memo()
    max_depth = kwargs.get("max_depth", MAX_DATABAG_DEPTH)
    max_breadth = kwargs.get("max_breadth", MAX_DATABAG_BREADTH)

    def _serialize_node(obj, depth=0):
        if depth >= max_depth:
            return None

        with memo.memoize(obj) as is_cycle:
            if is_cycle:
                return CYCLE_MARKER

            for processor in global_repr_processors:
                try:
                    rv = processor(obj, kwargs)
                    if rv is not NotImplemented:
                        return rv
                except Exception:
                    capture_internal_exception(sys.exc_info())

            if obj is None or isinstance(obj, (bool, number_types)):
                return obj

            if isinstance(obj, datetime):
                return format_timestamp(obj)

            if isinstance(obj, AnnotatedValue):
                return _serialize_node(obj.value, depth)

            if isinstance(obj, string_types):
                return strip_string(obj)

            if isinstance(obj, binary_sequence_types):
                try:
                    return strip_string(obj.decode("utf-8", "replace"))
                except Exception:
                    capture_internal_exception(sys.exc_info())
                    return "<failed to decode utf-8>"

            if isinstance(obj, Set):
                obj = list(obj)

            if isinstance(obj, Sequence):
                return [
                    _serialize_node(x, depth + 1)
                    for x in obj[:max_breadth]
                ]

            if isinstance(obj, Mapping):
                rv = {}  # type: Dict[str, Any]
                for i, (k, v) in enumerate(iteritems(obj)):
                    if i >= max_breadth:
                        break
                    if not isinstance(k, string_types):
                        k = safe_repr(k)
                    rv[k] = _serialize_node(v, depth + 1)
                return rv

            return safe_repr(obj)

    with disable_capture_event():
        return _serialize_node(event)

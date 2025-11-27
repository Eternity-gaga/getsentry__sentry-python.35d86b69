from sentry_sdk.hub import Hub
from sentry_sdk.utils import ContextVar
from sentry_sdk.integrations import Integration
from sentry_sdk.scope import add_global_event_processor

from sentry_sdk._types import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Optional

    from sentry_sdk._types import Event, Hint


class DedupeIntegration(Integration):
    identifier = 'dedupe'

    def __init__(self):
        """Initializes the deduplication integration."""
        self._last_event = None
        self._last_event_hash = None

    @staticmethod
    def setup_once():
        """Installs the deduplication integration globally."""
        def processor(event, hint):
            # type: (Event, Optional[Hint]) -> Optional[Event]
            hub = Hub.current
            integration = hub.get_integration(DedupeIntegration)
            if integration is None:
                return event

            current_hash = hash(str(event.get("exception", event.get("stacktrace", event))))
            if integration._last_event_hash == current_hash:
                return None  # Skip duplicate event

            integration._last_event = event
            integration._last_event_hash = current_hash
            return event

        add_global_event_processor(processor)

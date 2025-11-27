from __future__ import absolute_import

import sys

from sentry_sdk.hub import Hub
from sentry_sdk.integrations import Integration
from sentry_sdk.scope import add_global_event_processor

from sentry_sdk._types import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Optional

    from sentry_sdk._types import Event, Hint


class ArgvIntegration(Integration):
    identifier = "argv"

    @staticmethod
    def setup_once():
        """TODO: Implement this function"""
        argv = sys.argv

        def event_processor(event, hint):
            # type: (Event, Hint) -> Optional[Event]
            if event.get("extra") is None:
                event["extra"] = {}
            event["extra"]["sys.argv"] = argv
            return event

        add_global_event_processor(event_processor)

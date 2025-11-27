import sentry_sdk.hub
import sentry_sdk.utils
import sentry_sdk.integrations
import sentry_sdk.integrations.wsgi
from sentry_sdk._types import TYPE_CHECKING

from trytond.exceptions import TrytonException  # type: ignore
from trytond.wsgi import app  # type: ignore

if TYPE_CHECKING:
    from typing import Any


# TODO: trytond-worker, trytond-cron and trytond-admin intergations


class TrytondWSGIIntegration(sentry_sdk.integrations.Integration):
    identifier = 'trytond_wsgi'

    def __init__(self):
        """Initialize the Trytond WSGI integration."""
        pass

    @staticmethod
    def setup_once():
        """Setup the Trytond WSGI integration.
        
        This wraps Trytond's WSGI application with Sentry's error capturing middleware.
        """
        old_app = app.wsgi_app

        def sentry_patched_app(environ, start_response):
            hub = sentry_sdk.hub.Hub.current
            integration = hub.get_integration(TrytondWSGIIntegration)
            if integration is None:
                return old_app(environ, start_response)

            sentry_wrapped = sentry_sdk.integrations.wsgi.SentryWsgiMiddleware(
                lambda e, s: old_app(e, s)
            )

            return sentry_wrapped(environ, start_response)

        app.wsgi_app = sentry_patched_app

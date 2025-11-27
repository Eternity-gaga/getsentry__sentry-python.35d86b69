import os
import mimetypes

from sentry_sdk._types import TYPE_CHECKING
from sentry_sdk.envelope import Item, PayloadRef

if TYPE_CHECKING:
    from typing import Optional, Union, Callable


class Attachment(object):

    def __repr__(self):
        # type: () -> str
        return "<Attachment %r>" % (self.filename,)

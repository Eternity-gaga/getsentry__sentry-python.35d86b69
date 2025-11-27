from sentry_sdk import Hub
from sentry_sdk._types import MYPY
from sentry_sdk.consts import OP
from sentry_sdk.integrations import DidNotEnable
from sentry_sdk.tracing import Transaction, TRANSACTION_SOURCE_CUSTOM

if MYPY:
    from typing import Callable, Optional
    from google.protobuf.message import Message

try:
    import grpc
    from grpc import ServicerContext, HandlerCallDetails, RpcMethodHandler
except ImportError:
    raise DidNotEnable("grpcio is not installed")


class ServerInterceptor(grpc.ServerInterceptor):

    def __init__(self, find_name=None):
        """Initialize the interceptor with an optional custom name finder function.
        
        Args:
            find_name: Optional callable that takes a context and returns a string name.
        """
        self._find_name = find_name

    def intercept_service(self, continuation, handler_call_details):
        """Intercept incoming RPCs and wrap them with Sentry transaction tracing.
        
        Args:
            continuation: Function to continue processing the RPC.
            handler_call_details: Details about the RPC call.
            
        Returns:
            The RPC handler wrapped with Sentry tracing.
        """
        handler = continuation(handler_call_details)

        if not handler.request_streaming and not handler.response_streaming:
            # Only trace unary-unary calls
            original_handler = handler.unary_unary

            def wrapped_handler(request, context):
                hub = Hub.current
                if hub.get_integration(ServerInterceptor) is None:
                    return original_handler(request, context)

                method = handler_call_details.method
                name = self._find_name(context) if self._find_name else method

                with hub.start_transaction(
                    name=name,
                    op=OP.GRPC_SERVER,
                    source=TRANSACTION_SOURCE_CUSTOM,
                ) as transaction:
                    try:
                        response = original_handler(request, context)
                        transaction.set_status("ok")
                        return response
                    except Exception as e:
                        transaction.set_status("internal_error")
                        raise
                    finally:
                        transaction.set_data("rpc.method", method)

            handler.unary_unary = wrapped_handler

        return handler

    @staticmethod
    def _find_name(context):
        """Default implementation to extract a name from the gRPC context.
        
        Args:
            context: The gRPC servicer context.
            
        Returns:
            A string representing the operation name.
        """
        return context.method()

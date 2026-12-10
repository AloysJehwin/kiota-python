from typing import Optional

import httpx

from .middleware import REQUEST_OPTIONS_KEY, BaseMiddleware
from .options import SunsetHandlerOption

SUNSET_ENABLE_KEY = "com.microsoft.kiota.handler.sunset.enable"
SUNSET_HEADER_RECEIVED_EVENT_KEY = "com.microsoft.kiota.handler.sunset.header_received"
SUNSET_DATE_KEY = "http.response.header.sunset"
SUNSET_LINK_KEY = "com.microsoft.kiota.handler.sunset.link"

SUNSET_HEADER = "Sunset"
LINK_HEADER = "Link"
SUNSET_RELATION_TYPE = "sunset"


class SunsetHandler(BaseMiddleware):
    """Reports the Sunset response header (RFC 8594).

    When a response carries a Sunset header, an event is added to the handler span with the
    sunset date and, if present, the target of the Link header with the "sunset" relation
    type (RFC 8288). The request URI is never recorded.
    """

    def __init__(self, options: Optional[SunsetHandlerOption] = None) -> None:
        """Create an instance of SunsetHandler

        Args:
            options (SunsetHandlerOption, optional): Default options to apply to the handler.
            A new SunsetHandlerOption (enabled) when not provided.
        """
        super().__init__()
        self.options = SunsetHandlerOption() if options is None else options

    async def send(
        self, request: httpx.Request, transport: httpx.AsyncBaseTransport
    ) -> httpx.Response:
        """To execute the current middleware

        Args:
            request (httpx.Request): The prepared request object
            transport(httpx.AsyncBaseTransport): The HTTP transport to use

        Returns:
            Response: The response object.
        """
        if request is None:
            raise TypeError("request cannot be null")

        current_options = self._get_current_options(request)
        if not current_options.enabled:
            return await super().send(request, transport)

        span = self._create_observability_span(request, "SunsetHandler_send")
        try:
            span.set_attribute(SUNSET_ENABLE_KEY, True)
            response = await super().send(request, transport)
            sunset_date = response.headers.get(SUNSET_HEADER)
            if sunset_date is not None:
                attributes = {SUNSET_DATE_KEY: sunset_date}
                sunset_link = get_sunset_link(response.headers.get_list(LINK_HEADER))
                if sunset_link is not None:
                    attributes[SUNSET_LINK_KEY] = sunset_link
                span.add_event(SUNSET_HEADER_RECEIVED_EVENT_KEY, attributes)
            return response
        except Exception as exc:
            span.record_exception(exc)
            raise
        finally:
            span.end()

    def _get_current_options(self, request: httpx.Request) -> SunsetHandlerOption:
        """Returns the options to use for the request. Overrides default options if
        request options are passed.

        Args:
            request (httpx.Request): The prepared request object

        Returns:
            SunsetHandlerOption: The options to be used.
        """
        request_options = request.extensions.get(REQUEST_OPTIONS_KEY)
        if request_options:
            current_options: SunsetHandlerOption = request_options.get(
                SunsetHandlerOption.get_key(), self.options
            )
            return current_options
        return self.options


def get_sunset_link(link_header_values: list[str]) -> Optional[str]:
    """Returns the target of the first link with the "sunset" relation type.

    Args:
        link_header_values (list[str]): The values of the Link response headers

    Returns:
        Optional[str]: The target of the sunset link, or None if there is none.
    """
    for header_value in link_header_values:
        for link_value in _split_outside_quotes_and_brackets(header_value, ","):
            link = link_value.strip()
            if not link.startswith("<"):
                continue
            target_end = link.find(">")
            if target_end < 0:
                continue
            target = link[1:target_end].strip()
            for parameter in _split_outside_quotes_and_brackets(link[target_end + 1:], ";"):
                name, separator, relation_types = parameter.partition("=")
                if not separator or name.strip().lower() != "rel":
                    continue
                relation_types = relation_types.strip()
                if len(relation_types) >= 2 and relation_types[0] == relation_types[-1] == '"':
                    relation_types = relation_types[1:-1]
                if target and SUNSET_RELATION_TYPE in relation_types.lower().split():
                    return target
    return None


def _split_outside_quotes_and_brackets(value: str, separator: str) -> list[str]:
    parts = []
    in_quotes = False
    in_brackets = False
    start = 0
    for index, char in enumerate(value):
        if char == '"' and not in_brackets:
            in_quotes = not in_quotes
        elif char == "<" and not in_quotes:
            in_brackets = True
        elif char == ">" and not in_quotes:
            in_brackets = False
        elif char == separator and not in_quotes and not in_brackets:
            parts.append(value[start:index])
            start = index + 1
    parts.append(value[start:])
    return parts

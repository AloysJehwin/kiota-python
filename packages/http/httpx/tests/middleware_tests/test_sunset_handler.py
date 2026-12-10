import pytest

import httpx
from kiota_http.middleware import REQUEST_OPTIONS_KEY, SunsetHandler
from kiota_http.middleware.options import SunsetHandlerOption
from kiota_http.middleware.sunset_handler import (
    SUNSET_DATE_KEY,
    SUNSET_ENABLE_KEY,
    SUNSET_HEADER_RECEIVED_EVENT_KEY,
    SUNSET_LINK_KEY,
    get_sunset_link,
)

BASE_URL = "https://graph.microsoft.com/v1.0/me?secret=value"
SUNSET_DATE = "Sat, 31 Dec 2050 23:59:59 GMT"


def transport_returning(headers):
    return httpx.MockTransport(lambda request: httpx.Response(200, headers=headers))


def sunset_events(span_exporter):
    spans = [s for s in span_exporter.get_finished_spans() if s.name == "SunsetHandler_send"]
    return spans, [e for s in spans for e in s.events if e.name == SUNSET_HEADER_RECEIVED_EVENT_KEY]


def test_no_config():
    handler = SunsetHandler()
    assert handler.options.enabled is True
    assert handler.options.get_key() == "SunsetHandlerOption"


def test_custom_config():
    handler = SunsetHandler(options=SunsetHandlerOption(enabled=False))
    assert handler.options.enabled is False


@pytest.mark.asyncio
async def test_records_sunset_date_and_link(span_exporter):
    transport = transport_returning(
        [
            ("Sunset", SUNSET_DATE),
            ("Link", '<https://example.com/sunset-policy>; rel="sunset"'),
        ]
    )

    response = await SunsetHandler().send(httpx.Request("GET", BASE_URL), transport)

    assert response.status_code == 200
    spans, events = sunset_events(span_exporter)
    assert len(spans) == 1
    assert spans[0].attributes[SUNSET_ENABLE_KEY] is True
    assert len(events) == 1
    assert dict(events[0].attributes) == {
        SUNSET_DATE_KEY: SUNSET_DATE,
        SUNSET_LINK_KEY: "https://example.com/sunset-policy",
    }


@pytest.mark.asyncio
async def test_records_sunset_date_without_link(span_exporter):
    transport = transport_returning(
        [
            ("Sunset", SUNSET_DATE),
            ("Link", '<https://example.com/next>; rel="next"'),
        ]
    )

    await SunsetHandler().send(httpx.Request("GET", BASE_URL), transport)

    _, events = sunset_events(span_exporter)
    assert len(events) == 1
    assert dict(events[0].attributes) == {SUNSET_DATE_KEY: SUNSET_DATE}


@pytest.mark.asyncio
async def test_does_not_record_the_request_uri(span_exporter):
    transport = transport_returning([("Sunset", SUNSET_DATE)])

    await SunsetHandler().send(httpx.Request("GET", BASE_URL), transport)

    spans, events = sunset_events(span_exporter)
    recorded = list(spans[0].attributes.values()) + list(events[0].attributes.values())
    assert not any("graph.microsoft.com" in str(value) for value in recorded)


@pytest.mark.asyncio
async def test_no_event_without_sunset_header(span_exporter):
    transport = transport_returning([("Link", '<https://example.com/policy>; rel="sunset"')])

    await SunsetHandler().send(httpx.Request("GET", BASE_URL), transport)

    spans, events = sunset_events(span_exporter)
    assert len(spans) == 1
    assert events == []


@pytest.mark.asyncio
async def test_disabled_handler_does_nothing(span_exporter):
    transport = transport_returning([("Sunset", SUNSET_DATE)])
    handler = SunsetHandler(SunsetHandlerOption(enabled=False))

    response = await handler.send(httpx.Request("GET", BASE_URL), transport)

    assert response.headers["Sunset"] == SUNSET_DATE
    spans, _ = sunset_events(span_exporter)
    assert spans == []


@pytest.mark.asyncio
async def test_request_option_overrides_handler_option(span_exporter):
    transport = transport_returning([("Sunset", SUNSET_DATE)])

    disabled_request = httpx.Request("GET", BASE_URL)
    disabled_request.extensions[REQUEST_OPTIONS_KEY] = {
        SunsetHandlerOption.get_key(): SunsetHandlerOption(enabled=False)
    }
    await SunsetHandler().send(disabled_request, transport)
    _, events = sunset_events(span_exporter)
    assert events == []

    enabled_request = httpx.Request("GET", BASE_URL)
    enabled_request.extensions[REQUEST_OPTIONS_KEY] = {
        SunsetHandlerOption.get_key(): SunsetHandlerOption(enabled=True)
    }
    await SunsetHandler(SunsetHandlerOption(enabled=False)).send(enabled_request, transport)
    _, events = sunset_events(span_exporter)
    assert len(events) == 1


@pytest.mark.asyncio
async def test_records_exception_and_ends_span(span_exporter):

    def failing(request):
        raise httpx.ConnectError("network failure", request=request)

    with pytest.raises(httpx.ConnectError):
        await SunsetHandler().send(httpx.Request("GET", BASE_URL), httpx.MockTransport(failing))

    spans, _ = sunset_events(span_exporter)
    assert len(spans) == 1
    assert any(event.name == "exception" for event in spans[0].events)


@pytest.mark.parametrize(
    "values,expected",
    [
        (
            [
                '<https://example.com/next>; rel="next", '
                '<https://example.com/policy>; rel="deprecation sunset"; type="text/html"'
            ],
            "https://example.com/policy",
        ),
        (
            [
                "<https://example.com/next>; rel=next",
                '<https://example.com/a,b>; title="x, y; z"; REL=Sunset',
            ],
            "https://example.com/a,b",
        ),
        (['<https://example.com/next>; rel="next"'], None),
        (["not a link"], None),
        (["<>; rel=sunset"], None),
        ([], None),
    ],
)
def test_get_sunset_link(values, expected):
    assert get_sunset_link(values) == expected

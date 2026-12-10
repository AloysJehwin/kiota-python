# ------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation.  All Rights Reserved.
# Licensed under the MIT License.
# See License in the project root for license information.
# ------------------------------------------------------------------------------

from unittest.mock import Mock

import pytest

from kiota_abstractions.serialization import (
    KiotaJsonSerializer,
    KiotaSerializer,
    Parsable,
    ParseNode,
    ParseNodeFactory,
    ParseNodeFactoryRegistry,
    SerializationWriter,
    SerializationWriterFactory,
    SerializationWriterFactoryRegistry,
)

CONTENT_TYPE = "application/json"


@pytest.fixture
def writer(monkeypatch):
    writer = Mock(spec=SerializationWriter)
    writer.get_serialized_content.return_value = b'{"id": "1"}'
    factory = Mock(spec=SerializationWriterFactory)
    factory.get_valid_content_type.return_value = CONTENT_TYPE
    factory.get_serialization_writer.return_value = writer
    monkeypatch.setattr(
        SerializationWriterFactoryRegistry(), "CONTENT_TYPE_ASSOCIATED_FACTORIES",
        {CONTENT_TYPE: factory}
    )
    return writer


@pytest.fixture
def parse_node(monkeypatch):
    parse_node = Mock(spec=ParseNode)
    factory = Mock(spec=ParseNodeFactory)
    factory.get_valid_content_type.return_value = CONTENT_TYPE
    factory.get_root_parse_node.return_value = parse_node
    monkeypatch.setattr(
        ParseNodeFactoryRegistry(), "CONTENT_TYPE_ASSOCIATED_FACTORIES", {CONTENT_TYPE: factory}
    )
    return parse_node, factory


def test_serialize_writes_the_model_at_the_root(writer):
    model = Mock(spec=Parsable)

    assert KiotaSerializer.serialize(CONTENT_TYPE, model) == b'{"id": "1"}'
    writer.write_object_value.assert_called_once_with(None, model)


def test_serialize_as_string_decodes_utf8(writer):
    writer.get_serialized_content.return_value = '{"name": "Zoë"}'.encode("utf-8")

    assert KiotaSerializer.serialize_as_string(
        CONTENT_TYPE, Mock(spec=Parsable)
    ) == '{"name": "Zoë"}'


def test_serialize_collection_writes_a_list(writer):
    models = (Mock(spec=Parsable), Mock(spec=Parsable))

    KiotaSerializer.serialize_collection(CONTENT_TYPE, models)

    writer.write_collection_of_object_values.assert_called_once_with(None, list(models))


def test_serialize_collection_as_string(writer):
    writer.get_serialized_content.return_value = b'[{"id": "1"}]'

    assert KiotaSerializer.serialize_collection_as_string(
        CONTENT_TYPE, [Mock(spec=Parsable)]
    ) == '[{"id": "1"}]'


def test_serialize_uses_the_registry_media_type_matching(writer):
    KiotaSerializer.serialize("application/vnd.microsoft+json; charset=utf-8", Mock(spec=Parsable))

    writer.write_object_value.assert_called_once()


@pytest.mark.parametrize("content_type", ["", None])
def test_serialize_rejects_an_empty_content_type(writer, content_type):
    with pytest.raises(ValueError):
        KiotaSerializer.serialize(content_type, Mock(spec=Parsable))


def test_serialize_rejects_none(writer):
    with pytest.raises(ValueError):
        KiotaSerializer.serialize(CONTENT_TYPE, None)
    with pytest.raises(ValueError):
        KiotaSerializer.serialize_collection(CONTENT_TYPE, None)


def test_deserialize_reads_the_root_object(parse_node):
    node, factory = parse_node
    model_factory = Mock()

    result = KiotaSerializer.deserialize(CONTENT_TYPE, b'{"id": "1"}', model_factory)

    assert result is node.get_object_value.return_value
    node.get_object_value.assert_called_once_with(model_factory)
    factory.get_root_parse_node.assert_called_once_with(CONTENT_TYPE, b'{"id": "1"}')


def test_deserialize_encodes_strings_as_utf8(parse_node):
    _, factory = parse_node

    KiotaSerializer.deserialize(CONTENT_TYPE, '{"name": "Zoë"}', Mock())

    factory.get_root_parse_node.assert_called_once_with(
        CONTENT_TYPE, '{"name": "Zoë"}'.encode("utf-8")
    )


def test_deserialize_collection(parse_node):
    node, _ = parse_node
    models = [Mock(spec=Parsable)]
    node.get_collection_of_object_values.return_value = models
    model_factory = Mock()

    assert KiotaSerializer.deserialize_collection(CONTENT_TYPE, "[]", model_factory) is models
    node.get_collection_of_object_values.assert_called_once_with(model_factory)


def test_deserialize_collection_returns_an_empty_list_for_no_values(parse_node):
    node, _ = parse_node
    node.get_collection_of_object_values.return_value = None

    assert KiotaSerializer.deserialize_collection(CONTENT_TYPE, "null", Mock()) == []


def test_deserialize_validates_arguments(parse_node):
    with pytest.raises(ValueError):
        KiotaSerializer.deserialize("", "{}", Mock())
    with pytest.raises(ValueError):
        KiotaSerializer.deserialize(CONTENT_TYPE, None, Mock())
    with pytest.raises(ValueError):
        KiotaSerializer.deserialize(CONTENT_TYPE, "{}", None)


def test_json_serializer_uses_the_json_content_type(writer, parse_node):
    node, factory = parse_node
    model = Mock(spec=Parsable)
    model_factory = Mock()
    node.get_collection_of_object_values.return_value = [model]

    assert KiotaJsonSerializer.serialize(model) == b'{"id": "1"}'
    assert KiotaJsonSerializer.serialize_as_string(model) == '{"id": "1"}'
    assert KiotaJsonSerializer.serialize_collection([model]) == b'{"id": "1"}'
    assert KiotaJsonSerializer.serialize_collection_as_string([model]) == '{"id": "1"}'
    assert KiotaJsonSerializer.deserialize(
        "{}", model_factory
    ) is node.get_object_value.return_value
    assert KiotaJsonSerializer.deserialize_collection(b"[]", model_factory) == [model]
    assert {call.args[0] for call in factory.get_root_parse_node.call_args_list} == {CONTENT_TYPE}


def test_unregistered_content_type_raises(writer):
    with pytest.raises(Exception, match="does not have a factory registered"):
        KiotaSerializer.serialize("text/plain", Mock(spec=Parsable))

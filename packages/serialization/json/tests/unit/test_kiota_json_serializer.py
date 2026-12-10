import json
from uuid import UUID

import pytest
from kiota_abstractions.serialization import (
    KiotaJsonSerializer,
    ParseNodeFactoryRegistry,
    SerializationWriterFactoryRegistry,
)

from kiota_serialization_json.json_parse_node_factory import JsonParseNodeFactory
from kiota_serialization_json.json_serialization_writer_factory import (
    JsonSerializationWriterFactory,
)

from ..helpers import OfficeLocation, User


@pytest.fixture(autouse=True)
def json_registries(monkeypatch):
    monkeypatch.setattr(
        SerializationWriterFactoryRegistry(), "CONTENT_TYPE_ASSOCIATED_FACTORIES",
        {"application/json": JsonSerializationWriterFactory()}
    )
    monkeypatch.setattr(
        ParseNodeFactoryRegistry(), "CONTENT_TYPE_ASSOCIATED_FACTORIES",
        {"application/json": JsonParseNodeFactory()}
    )


def make_user(user_id, phone):
    return User(
        id=UUID(user_id),
        office_location=OfficeLocation.Dunhill,
        mobile_phone=phone,
        is_active=True,
    )


def test_round_trips_a_model():
    user = make_user("8f841f30-e6e3-439a-a812-ebd369559c36", "+1 234 567 890")

    content = KiotaJsonSerializer.serialize_as_string(user)
    result = KiotaJsonSerializer.deserialize(content, User)

    assert json.loads(content)["mobile_phone"] == "+1 234 567 890"
    assert result.id == user.id
    assert result.office_location == OfficeLocation.Dunhill
    assert result.mobile_phone == user.mobile_phone
    assert result.is_active is True


def test_round_trips_a_collection():
    users = [
        make_user("8f841f30-e6e3-439a-a812-ebd369559c36", "1"),
        make_user("0f841f30-e6e3-439a-a812-ebd369559c36", "2"),
    ]

    content = KiotaJsonSerializer.serialize_collection(users)
    result = KiotaJsonSerializer.deserialize_collection(content, User)

    assert isinstance(json.loads(content), list)
    assert [u.id for u in result] == [u.id for u in users]
    assert [u.mobile_phone for u in result] == ["1", "2"]

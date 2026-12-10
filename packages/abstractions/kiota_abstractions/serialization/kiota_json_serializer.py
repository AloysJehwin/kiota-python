# ------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation.  All Rights Reserved.
# Licensed under the MIT License.
# See License in the project root for license information.
# ------------------------------------------------------------------------------
from __future__ import annotations

from collections.abc import Iterable
from typing import Union

from .kiota_serializer import KiotaSerializer, T
from .parsable import Parsable
from .parsable_factory import ParsableFactory


class KiotaJsonSerializer:
    """Helper methods to serialize and deserialize kiota models as JSON.

    The JSON serialization library has to be registered in the default registries first
    (generated clients do this when the client is created).
    """

    CONTENT_TYPE = "application/json"

    @staticmethod
    def serialize(value: Parsable) -> bytes:
        """Serializes the given model to JSON.

        Args:
            value (Parsable): The model to serialize.

        Returns:
            bytes: The serialized model.
        """
        return KiotaSerializer.serialize(KiotaJsonSerializer.CONTENT_TYPE, value)

    @staticmethod
    def serialize_as_string(value: Parsable) -> str:
        """Serializes the given model to a JSON string.

        Args:
            value (Parsable): The model to serialize.

        Returns:
            str: The serialized model.
        """
        return KiotaSerializer.serialize_as_string(KiotaJsonSerializer.CONTENT_TYPE, value)

    @staticmethod
    def serialize_collection(values: Iterable[Parsable]) -> bytes:
        """Serializes the given collection of models to JSON.

        Args:
            values (Iterable[Parsable]): The models to serialize.

        Returns:
            bytes: The serialized models.
        """
        return KiotaSerializer.serialize_collection(KiotaJsonSerializer.CONTENT_TYPE, values)

    @staticmethod
    def serialize_collection_as_string(values: Iterable[Parsable]) -> str:
        """Serializes the given collection of models to a JSON string.

        Args:
            values (Iterable[Parsable]): The models to serialize.

        Returns:
            str: The serialized models.
        """
        return KiotaSerializer.serialize_collection_as_string(
            KiotaJsonSerializer.CONTENT_TYPE, values
        )

    @staticmethod
    def deserialize(value: Union[bytes, str], factory: ParsableFactory[T]) -> T:
        """Deserializes the given JSON payload to a model.

        Args:
            value (Union[bytes, str]): The payload to deserialize.
            factory (ParsableFactory): The factory creating the model, usually the model
            class itself.

        Returns:
            The deserialized model.
        """
        return KiotaSerializer.deserialize(KiotaJsonSerializer.CONTENT_TYPE, value, factory)

    @staticmethod
    def deserialize_collection(value: Union[bytes, str], factory: ParsableFactory[T]) -> list[T]:
        """Deserializes the given JSON payload to a collection of models.

        Args:
            value (Union[bytes, str]): The payload to deserialize.
            factory (ParsableFactory): The factory creating each model, usually the model
            class itself.

        Returns:
            list: The deserialized models, empty when the payload holds no collection.
        """
        return KiotaSerializer.deserialize_collection(
            KiotaJsonSerializer.CONTENT_TYPE, value, factory
        )

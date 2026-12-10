# ------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation.  All Rights Reserved.
# Licensed under the MIT License.
# See License in the project root for license information.
# ------------------------------------------------------------------------------
from __future__ import annotations

from collections.abc import Iterable
from typing import TypeVar, Union

from .parsable import Parsable
from .parsable_factory import ParsableFactory
from .parse_node import ParseNode
from .parse_node_factory_registry import ParseNodeFactoryRegistry
from .serialization_writer import SerializationWriter
from .serialization_writer_factory_registry import SerializationWriterFactoryRegistry

T = TypeVar("T", bound=Parsable)

_ENCODING = "utf-8"


class KiotaSerializer:
    """Helper methods to serialize and deserialize kiota models for a given content type.

    The serialization writers and parse nodes come from the default
    SerializationWriterFactoryRegistry and ParseNodeFactoryRegistry, so the matching
    serialization library has to be registered first (generated clients do this when the
    client is created).
    """

    @staticmethod
    def serialize(content_type: str, value: Parsable) -> bytes:
        """Serializes the given model.

        Args:
            content_type (str): The content type to serialize to.
            value (Parsable): The model to serialize.

        Returns:
            bytes: The serialized model.
        """
        if value is None:
            raise ValueError("value cannot be None")
        writer = KiotaSerializer._get_serialization_writer(content_type)
        writer.write_object_value(None, value)
        return writer.get_serialized_content()

    @staticmethod
    def serialize_as_string(content_type: str, value: Parsable) -> str:
        """Serializes the given model to a string.

        Args:
            content_type (str): The content type to serialize to.
            value (Parsable): The model to serialize.

        Returns:
            str: The serialized model.
        """
        return KiotaSerializer.serialize(content_type, value).decode(_ENCODING)

    @staticmethod
    def serialize_collection(content_type: str, values: Iterable[Parsable]) -> bytes:
        """Serializes the given collection of models.

        Args:
            content_type (str): The content type to serialize to.
            values (Iterable[Parsable]): The models to serialize.

        Returns:
            bytes: The serialized models.
        """
        if values is None:
            raise ValueError("values cannot be None")
        writer = KiotaSerializer._get_serialization_writer(content_type)
        writer.write_collection_of_object_values(None, list(values))
        return writer.get_serialized_content()

    @staticmethod
    def serialize_collection_as_string(content_type: str, values: Iterable[Parsable]) -> str:
        """Serializes the given collection of models to a string.

        Args:
            content_type (str): The content type to serialize to.
            values (Iterable[Parsable]): The models to serialize.

        Returns:
            str: The serialized models.
        """
        return KiotaSerializer.serialize_collection(content_type, values).decode(_ENCODING)

    @staticmethod
    def deserialize(content_type: str, value: Union[bytes, str], factory: ParsableFactory[T]) -> T:
        """Deserializes the given payload to a model.

        Args:
            content_type (str): The content type of the payload.
            value (Union[bytes, str]): The payload to deserialize.
            factory (ParsableFactory): The factory creating the model, usually the model
            class itself.

        Returns:
            The deserialized model.
        """
        return KiotaSerializer._get_root_parse_node(content_type, value,
                                                    factory).get_object_value(factory)

    @staticmethod
    def deserialize_collection(
        content_type: str, value: Union[bytes, str], factory: ParsableFactory[T]
    ) -> list[T]:
        """Deserializes the given payload to a collection of models.

        Args:
            content_type (str): The content type of the payload.
            value (Union[bytes, str]): The payload to deserialize.
            factory (ParsableFactory): The factory creating each model, usually the model
            class itself.

        Returns:
            list: The deserialized models, empty when the payload holds no collection.
        """
        values = KiotaSerializer._get_root_parse_node(content_type, value, factory
                                                      ).get_collection_of_object_values(factory)
        return values if values is not None else []

    @staticmethod
    def _get_serialization_writer(content_type: str) -> SerializationWriter:
        if not content_type:
            raise ValueError("content_type cannot be empty")
        return SerializationWriterFactoryRegistry().get_serialization_writer(content_type)

    @staticmethod
    def _get_root_parse_node(
        content_type: str, value: Union[bytes, str], factory: ParsableFactory[T]
    ) -> ParseNode:
        if not content_type:
            raise ValueError("content_type cannot be empty")
        if value is None:
            raise ValueError("value cannot be None")
        if factory is None:
            raise ValueError("factory cannot be None")
        content = value.encode(_ENCODING) if isinstance(value, str) else value
        return ParseNodeFactoryRegistry().get_root_parse_node(content_type, content)

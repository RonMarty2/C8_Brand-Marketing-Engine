from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ImageAdapterPayload:
    provider: str
    model: str | None
    prompt: str
    constraints: list[str]
    metadata: dict[str, Any]


class ImageProviderAdapter(Protocol):
    """Adapter boundary for image providers such as Gemini Imagen or Ideogram."""

    provider: str

    def build_payload(self, prompt: str, constraints: list[str], metadata: dict[str, Any]) -> ImageAdapterPayload:
        """Build a provider payload without executing image generation."""


@dataclass(frozen=True)
class NullImageAdapter:
    """Default adapter: records intent but never calls an image provider."""

    provider: str = "none"
    model: str | None = None

    def build_payload(self, prompt: str, constraints: list[str], metadata: dict[str, Any]) -> ImageAdapterPayload:
        return ImageAdapterPayload(
            provider=self.provider,
            model=self.model,
            prompt=prompt,
            constraints=constraints,
            metadata=metadata,
        )


@dataclass(frozen=True)
class ConfiguredImageAdapter:
    """Explicit provider adapter. It only prepares payloads for another service."""

    provider: str
    model: str | None = None

    def build_payload(self, prompt: str, constraints: list[str], metadata: dict[str, Any]) -> ImageAdapterPayload:
        return ImageAdapterPayload(
            provider=self.provider,
            model=self.model,
            prompt=prompt,
            constraints=constraints,
            metadata=metadata,
        )


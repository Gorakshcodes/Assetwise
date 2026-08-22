"""Presentation helpers for a consistent, professional Streamlit interface."""

from __future__ import annotations

from functools import wraps
import re
from typing import Any, Callable

import streamlit as st


_EMOJI_PATTERN = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")


def strip_emojis(value: str) -> str:
    """Remove decorative emoji glyphs while retaining plain-language labels."""
    cleaned = _EMOJI_PATTERN.sub("", value)
    cleaned = re.sub(r"(?m)^[ \t]+", "", cleaned)
    cleaned = re.sub(r" {2,}", " ", cleaned)
    return cleaned.strip() if value.strip() else cleaned


def _clean_value(value: Any) -> Any:
    if isinstance(value, str):
        return strip_emojis(value)
    if isinstance(value, list):
        return [_clean_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_clean_value(item) for item in value)
    if isinstance(value, dict):
        return {key: _clean_value(item) for key, item in value.items()}
    return value


def _professionalize(method: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(method)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        return method(*_clean_value(args), **_clean_value(kwargs))

    return wrapped


def install_professional_text_rendering() -> None:
    """Apply emoji-free labels across the application once per process."""
    if getattr(st, "_apm_professional_text_installed", False):
        return

    text_methods = (
        "title",
        "header",
        "subheader",
        "markdown",
        "caption",
        "text",
        "write",
        "info",
        "success",
        "warning",
        "error",
        "exception",
        "button",
        "download_button",
        "form_submit_button",
        "checkbox",
        "radio",
        "selectbox",
        "multiselect",
        "file_uploader",
        "text_input",
        "text_area",
        "date_input",
        "number_input",
        "slider",
        "toggle",
        "expander",
        "tabs",
        "metric",
        "chat_input",
        "spinner",
        "status",
    )

    for method_name in text_methods:
        method = getattr(st, method_name, None)
        if method is not None:
            setattr(st, method_name, _professionalize(method))

    st._apm_professional_text_installed = True
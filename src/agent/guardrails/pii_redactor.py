from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

from agent.hooks.model import BaseHook, HookDecision, ToolOutput

# Government IDs and card numbers: never accepted from the user, never shown to the model.
_PAN = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.IGNORECASE)
_AADHAAR = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){13,16}(?!\d)")
_SENSITIVE_WORDS = re.compile(r"\b(?:pan\s*card|pancard|aadhaar|aadhar)\b", re.IGNORECASE)

# Contact details: allowed in the app, but masked before they go to the model.
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)")


def _luhn(number: str) -> bool:
    digits = [int(char) for char in number if char.isdigit()]
    if not 13 <= len(digits) <= 16:
        return False
    total = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2:
            digit = digit * 2 - 9 if digit > 4 else digit * 2
        total += digit
    return total % 10 == 0


def _card_found(text: str) -> bool:
    return any(_luhn(match.group()) for match in _CARD.finditer(text))


def contains_sensitive_id(text: str) -> bool:
    return bool(
        _SENSITIVE_WORDS.search(text)
        or _PAN.search(text)
        or _AADHAAR.search(text)
        or _card_found(text)
    )


def redact_ids(text: str) -> str:
    text = _PAN.sub("[REDACTED_ID]", text)
    text = _AADHAAR.sub("[REDACTED_ID]", text)
    return _CARD.sub(lambda m: "[REDACTED_CARD]" if _luhn(m.group()) else m.group(), text)


def redact_contacts(text: str) -> str:
    return _PHONE.sub("[REDACTED_PHONE]", _EMAIL.sub("[REDACTED_EMAIL]", text))


class PIIRedactor(BaseHook):

    def on_request_received(self, ctx, value: str) -> HookDecision:
        if contains_sensitive_id(value):
            return HookDecision.deny("Message contains a government ID or card number", value)
        return HookDecision.allow(value)

    def before_model(self, ctx, value: Any) -> HookDecision:
        if not isinstance(value, str):
            return HookDecision.allow(value)
        redacted = redact_contacts(redact_ids(value))
        if redacted == value:
            return HookDecision.allow(value)
        return HookDecision.modify(redacted, "masked PII before model call")

    def after_tool(self, ctx, value: ToolOutput) -> HookDecision:
        redacted = redact_ids(value.output)
        if redacted == value.output:
            return HookDecision.allow(value)
        return HookDecision.modify(replace(value, output=redacted), "masked IDs in tool output")

    def after_model(self, ctx, value: str) -> HookDecision:
        redacted = redact_ids(value)
        if redacted == value:
            return HookDecision.allow(value)
        return HookDecision.modify(redacted, "masked IDs in answer")

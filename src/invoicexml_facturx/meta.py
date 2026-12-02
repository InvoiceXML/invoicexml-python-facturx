"""File detection results: what an uploaded file is and how to validate it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass
class ExtractMetaResponse:
    """What a file is: a ZUGFeRD, Factur-X or XRechnung PDF, a CII or UBL e-invoice,
    a regular PDF or any other file, plus the validation endpoint to call next.
    """

    type: str
    """``"hybrid-pdf"`` (a PDF carrying a ZUGFeRD, Factur-X or XRechnung invoice XML),
    ``"xml"`` (a CII or UBL e-invoice), ``"pdf"`` (a PDF without an invoice XML) or
    ``"other"`` (any other file, including XML that is no CII or UBL invoice)."""
    is_e_invoice: bool
    """``True`` for ``"hybrid-pdf"`` and ``"xml"``."""
    syntax: str | None = None
    """``"cii"`` or ``"ubl"``; ``None`` when the file is no e-invoice or its XML could not be read."""
    profile: str | None = None
    """The profile the document declares in its specification identifier, with the same
    values as the profile of a validation result, for example ``"en16931"``, ``"basic"``,
    ``"extended"``, ``"xrechnung"`` or ``"peppol-bis-3"``. ``None`` when the identifier is
    missing or not a known profile."""
    customization_id: str | None = None
    """The specification identifier exactly as the document declares it."""
    validate_with: str | None = None
    """The validation endpoint for this file, for example ``"/v1/validate/zugferd"``;
    ``None`` when the file is no e-invoice. A Factur-X or ZUGFeRD PDF gets
    ``"/v1/validate/zugferd"``, which runs the same checks as ``validate_facturx``."""
    has_attachments: bool = False
    """``True`` when the invoice XML embeds supporting documents, which
    ``extract_attachments`` returns."""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ExtractMetaResponse:
        return cls(
            type=data.get("type") or "",
            is_e_invoice=bool(data.get("isEInvoice")),
            syntax=data.get("syntax"),
            profile=data.get("profile"),
            customization_id=data.get("customizationId"),
            validate_with=data.get("validateWith"),
            has_attachments=bool(data.get("hasAttachments")),
        )

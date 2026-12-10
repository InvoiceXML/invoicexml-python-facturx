from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest

from conftest import sample_invoice
from invoicexml_facturx import (
    AdditionalSupportingDocument,
    EmailMessage,
    EmailSendResult,
    InvoiceDocument,
    InvoiceNote,
    InvoiceOptions,
    PaymentAccount,
    PaymentDetails,
    PriceDetails,
    RuleSet,
    SellerIdentifier,
    UblProfile,
    VatCategoryCode,
)
from invoicexml_facturx._serde import dumps, loads


def test_invoice_round_trips_through_json():
    original = sample_invoice()
    original.notes = ["Plain note", InvoiceNote("Indemnite forfaitaire pour frais de recouvrement : 40 EUR", "PMT")]

    copy = InvoiceDocument.from_dict(loads(dumps(original.to_dict())))

    assert copy.invoice_number == original.invoice_number
    assert copy.issue_date == date(2026, 9, 1)
    assert copy.notes[1].subject_code == "PMT"
    assert copy.lines[1].vat_information.rate == Decimal("5.5")
    assert copy.seller == original.seller


def test_notes_are_sent_as_objects():
    assert InvoiceDocument(notes=[InvoiceNote("Penalites", "PMD")]).to_dict() == {
        "notes": [{"note": "Penalites", "subjectCode": "PMD"}]}


def test_numbers_are_exact():
    payload = dumps(PriceDetails(net_price=0.1, gross_price="19.990").to_dict())
    assert payload == '{"netPrice":0.1,"grossPrice":19.990}'
    assert json.loads(payload)["netPrice"] == 0.1


def test_booleans_are_not_numbers():
    with pytest.raises(TypeError):
        PriceDetails(net_price=True).to_dict()


def test_rules_round_trip():
    assert InvoiceOptions(rules=[RuleSet.BR_FR]).to_dict() == {"rules": ["br-fr"]}
    assert InvoiceOptions(rules=["br-fr"]).to_dict() == {"rules": ["br-fr"]}
    assert InvoiceOptions.from_dict({"rules": ["br-fr"]}).rules == [RuleSet.BR_FR]
    assert InvoiceOptions.from_dict({"rules": ["future-set"]}).rules == ["future-set"]


def test_ubl_profile_round_trip():
    assert InvoiceOptions(profile=UblProfile.PEPPOL_BIS_3).to_dict() == {"profile": "peppol-bis-3"}
    assert InvoiceOptions(profile="nlcius").to_dict() == {"profile": "nlcius"}
    assert InvoiceOptions.from_dict({"profile": "xrechnung"}).profile is UblProfile.XRECHNUNG
    assert InvoiceOptions.from_dict({"profile": "future-profile"}).profile == "future-profile"


def test_records_take_positional_arguments():
    assert SellerIdentifier("12345678900012", "0009").to_dict() == {"identifier": "12345678900012", "schemeId": "0009"}
    assert SellerIdentifier("12345678900012").scheme_id is None
    assert VatCategoryCode.STANDARD_RATE == "S"


LEGACY_KEYS = ("paymentAccountIdentifier", "paymentAccountName", "bic")


def test_payment_accounts_are_sent_as_a_list():
    details = PaymentDetails(payment_accounts=[
        PaymentAccount(payment_account_identifier="FR7630006000011234567890189", bic="BDFEFRPPXXX"),
        PaymentAccount(payment_account_identifier="FR7630004000031234567890143", payment_account_name="Compte secondaire"),
    ])

    assert details.to_dict() == {"paymentAccounts": [
        {"paymentAccountIdentifier": "FR7630006000011234567890189", "bic": "BDFEFRPPXXX"},
        {"paymentAccountIdentifier": "FR7630004000031234567890143", "paymentAccountName": "Compte secondaire"},
    ]}


def test_payment_accounts_are_read_from_json():
    details = PaymentDetails.from_dict({"paymentAccounts": [
        {"paymentAccountIdentifier": "FR7630006000011234567890189", "bic": "BDFEFRPPXXX"},
        {"paymentAccountIdentifier": "FR7630004000031234567890143"},
    ]})

    assert details.payment_accounts == [
        PaymentAccount(payment_account_identifier="FR7630006000011234567890189", bic="BDFEFRPPXXX"),
        PaymentAccount(payment_account_identifier="FR7630004000031234567890143"),
    ]


def test_deprecated_constructor_keywords_fill_the_first_account():
    with pytest.warns(DeprecationWarning) as caught:
        details = PaymentDetails(payment_account_identifier="FR7630006000011234567890189", bic="BDFEFRPPXXX")

    assert [str(w.message).split(" is ")[0] for w in caught] == [
        "PaymentDetails.payment_account_identifier", "PaymentDetails.bic"]
    assert all(w.filename == __file__ for w in caught)

    assert details.payment_accounts == [PaymentAccount(payment_account_identifier="FR7630006000011234567890189",
                                                       bic="BDFEFRPPXXX")]
    sent = details.to_dict()
    assert sent == {"paymentAccounts": [{"paymentAccountIdentifier": "FR7630006000011234567890189", "bic": "BDFEFRPPXXX"}]}
    assert not any(key in sent for key in LEGACY_KEYS)


def test_deprecated_constructor_keyword_updates_an_existing_first_account():
    second = PaymentAccount(payment_account_identifier="FR7630004000031234567890143")
    with pytest.warns(DeprecationWarning):
        details = PaymentDetails(payment_accounts=[PaymentAccount(payment_account_identifier="FR761"), second], bic="BDFEFRPPXXX")

    assert details.payment_accounts == [PaymentAccount(payment_account_identifier="FR761", bic="BDFEFRPPXXX"), second]


def test_deprecated_attributes_read_the_first_account():
    details = PaymentDetails(payment_accounts=[
        PaymentAccount(payment_account_identifier="FR7630006000011234567890189", payment_account_name="Principal", bic="BDFEFRPPXXX"),
        PaymentAccount(payment_account_identifier="FR7630004000031234567890143"),
    ])

    with pytest.warns(DeprecationWarning, match=r"PaymentDetails\.bic is deprecated; use payment_accounts\[0\]\.bic"):
        assert details.bic == "BDFEFRPPXXX"
    with pytest.warns(DeprecationWarning):
        assert details.payment_account_identifier == "FR7630006000011234567890189"
    with pytest.warns(DeprecationWarning):
        assert details.payment_account_name == "Principal"
    with pytest.warns(DeprecationWarning):
        assert PaymentDetails().bic is None
    with pytest.warns(DeprecationWarning):
        assert PaymentDetails(payment_accounts=[]).payment_account_identifier is None


def test_deprecated_attributes_write_the_first_account():
    details = PaymentDetails()
    with pytest.warns(DeprecationWarning):
        details.payment_account_identifier = "FR7630006000011234567890189"
    with pytest.warns(DeprecationWarning):
        details.bic = "BDFEFRPPXXX"
    assert details.payment_accounts == [PaymentAccount(payment_account_identifier="FR7630006000011234567890189",
                                                       bic="BDFEFRPPXXX")]

    existing = PaymentDetails(payment_accounts=[PaymentAccount(payment_account_identifier="FR761"),
                                                PaymentAccount(payment_account_identifier="FR762")])
    with pytest.warns(DeprecationWarning):
        existing.payment_account_name = "Principal"
    assert existing.payment_accounts[0].payment_account_name == "Principal"
    assert existing.payment_accounts[1].payment_account_name is None
    assert "paymentAccountName" not in existing.to_dict()
    assert existing.to_dict()["paymentAccounts"][0]["paymentAccountName"] == "Principal"


def test_setting_a_deprecated_attribute_to_none_creates_no_account():
    details = PaymentDetails()
    with pytest.warns(DeprecationWarning):
        details.bic = None
    assert details.payment_accounts is None
    assert details.to_dict() == {}

    assert PaymentDetails(bic=None).payment_accounts is None


def test_bytes_are_base64():
    doc = AdditionalSupportingDocument(attachment=b"hello")
    assert doc.to_dict() == {"attachment": "aGVsbG8="}
    assert AdditionalSupportingDocument.from_dict({"attachment": "aGVsbG8="}).attachment == b"hello"


def test_email_message_serializes_to_the_wire_keys():
    message = EmailMessage(from_="factures@atelier.fr", to="c@client.fr", from_name="Atelier", reply_to="a@atelier.fr")

    assert message.to_dict() == {"from": "factures@atelier.fr", "fromName": "Atelier", "to": "c@client.fr",
                                 "replyTo": "a@atelier.fr"}


def test_email_message_requires_sender_and_recipient():
    with pytest.raises(TypeError):
        EmailMessage(to="c@client.fr")  # type: ignore[call-arg]


def test_printing_an_email_message_reveals_no_address_or_text():
    message = EmailMessage(from_="factures@atelier.fr", to="c@client.fr", from_name="Atelier", cc=["cc@atelier.fr"],
                           bcc=["bcc@atelier.fr"], reply_to="a@atelier.fr", subject="Facture", message="Bonjour")

    for printed in (repr(message), str(message), f"{message}"):
        for secret in ("factures@atelier.fr", "c@client.fr", "Atelier", "cc@atelier.fr", "bcc@atelier.fr",
                       "a@atelier.fr", "Facture", "Bonjour"):
            assert secret not in printed


def test_email_send_result_reads_the_answer():
    assert EmailSendResult.from_dict({"status": "accepted", "messageId": "0102abc", "new": 1}) == EmailSendResult(
        status="accepted", message_id="0102abc")

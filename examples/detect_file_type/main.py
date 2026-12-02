"""Tells what a file is, for example an attachment that reached your inbound mailbox, and
validates it when it is a Factur-X invoice.

extract_meta answers for any file: a Factur-X or ZUGFeRD PDF, a CII or UBL XML, a regular PDF
or anything else. For an e-invoice it names the validation endpoint to call next, and the
example calls the matching validate method of this package.
"""

from invoicexml_facturx import FacturXClient, FileUpload, InvoiceXmlApiError

# Replace these values with your own.
API_KEY = "YOUR_API_KEY"
FILE_PATH = "factures/piece-jointe.pdf"  # any file: a PDF, an XML, an image


def main() -> None:
    # Read the file first, so a wrong path stops the example before any API call.
    try:
        file = FileUpload.from_path(FILE_PATH)
    except FileNotFoundError:
        print(f"Could not find {FILE_PATH}.")
        print("Set FILE_PATH at the top of main.py to a file on your machine.")
        return

    client = FacturXClient(API_KEY)

    try:
        # 1. Tell what the file is. The type is read from the content, not the file name.
        meta = client.extract_meta(file)
    except InvoiceXmlApiError as error:
        # For example an invalid API key, or a PDF that cannot be opened.
        print(f"The API refused the request: {error}")
        return

    print(f"Type: {meta.type}")
    print(f"E-invoice: {meta.is_e_invoice}")
    print(f"Syntax: {meta.syntax}")
    print(f"Profile: {meta.profile}")
    print(f"Validate with: {meta.validate_with}")
    print(f"Has attachments: {meta.has_attachments}")

    if not meta.is_e_invoice:
        print("The file is not an e-invoice, so there is nothing to validate.")
        return

    # 2. Validate it with the method that matches the endpoint the answer names. Factur-X and
    #    ZUGFeRD PDFs are answered with /v1/validate/zugferd, which runs the same checks as
    #    validate_facturx.
    validators = {
        "/v1/validate/zugferd": client.validate_facturx,
    }
    validate = validators.get(meta.validate_with or "")
    if validate is None:
        print(f"Validate this file with {meta.validate_with}.")
        return

    try:
        result = validate(file)
    except InvoiceXmlApiError as error:
        print(f"The API refused the request: {error}")
        return

    print(f"Verdict: {'valid' if result.valid else 'not valid'}. {result.detail or ''}")
    for finding in result.errors:
        print(f"  error   [{finding.rule}] {finding.message}")


if __name__ == "__main__":
    main()

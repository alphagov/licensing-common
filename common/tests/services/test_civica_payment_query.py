import base64
from xml.etree import ElementTree as ET

import pytest
import requests

from common.models.authority_payment_account import CivicaPaymentAccountDetails
from common.services.civica_payment_query_service import CivicaPaymentQueryService

NAMESPACES = {
    "soap": "http://schemas.xmlsoap.org/soap/envelope/",
    "svc": "http://tempuri.org/QueryPayments/Service1",
    "epay": "http://altsql71/XMLSchema/epayments/standard",
}


@pytest.fixture
def mock_session(mocker):
    mocked_class = mocker.patch("common.services.civica_payment_query_service.requests.Session")
    session = mocked_class.return_value
    yield session


TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS = CivicaPaymentAccountDetails(
    auth_username="username",
    auth_password="password",
    payment_verify_url="https://example.test/service",
    merchant_id="merchant_id",
)


def test_civica_payment_query_service_query_payment_happy_path(mock_session, mocker):
    service = CivicaPaymentQueryService(TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS, "application_reference")
    body = service.build_payment_query_envelope()
    mocker.patch("common.services.civica_payment_query_service.BytesIO", return_value=body)

    service.query_payment()

    mock_session.post.assert_called_with(
        url=TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS.payment_verify_url,
        data=body,
    )


def test_civica_payment_query_builds_correct_query_message():
    service = CivicaPaymentQueryService(TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS, "application_reference")

    message = service.build_payment_query_envelope()

    root = ET.fromstring(message.read())

    assert root.tag == f"{{{NAMESPACES['soap']}}}Envelope"
    assert (
        root.find("soap:Body/svc:Query/epay:RequestMessage/epay:CallingApplicationIdentifier", NAMESPACES).text
        == "merchant_id"
    )
    assert (
        root.find("soap:Body/svc:Query/epay:RequestMessage/epay:CriteraList/epay:Value", NAMESPACES).text
        == "application_reference"
    )


def test_civica_payment_query_service_has_correct_session():
    session = CivicaPaymentQueryService(TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS, "application_reference").session

    prepared_session = session.prepare_request(requests.Request("POST", "https://example.test/service"))

    assert session.headers["Content-Type"] == "text/xml"
    assert session.headers["SOAPAction"] == "http://tempuri.org/QueryPayments/Service1/Query"

    expected_basic = f"Basic {base64.b64encode(b'username:password').decode()}"
    assert prepared_session.headers["Authorization"] == expected_basic

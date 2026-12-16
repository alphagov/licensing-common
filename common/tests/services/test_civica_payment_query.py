import base64
from xml.etree import ElementTree as ET

import pytest
import requests

from common.models.authority_payment_account import CivicaPaymentAccountDetails
from common.services.civica_payment_query_service import CivicaPaymentQueryException, CivicaPaymentQueryService

NAMESPACES = {
    "soap": "http://schemas.xmlsoap.org/soap/envelope/",
    "svc": "http://tempuri.org/QueryPayments/Service1",
    "epay": "http://altsql71/XMLSchema/epayments/standard",
}

TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS = CivicaPaymentAccountDetails(
    auth_username="username",
    auth_password="password",
    payment_verify_url="https://example.test/service",
    merchant_id="merchant_id",
)


@pytest.fixture
def mock_post(mocker):
    mocked_class = mocker.patch("common.services.civica_payment_query_service.requests.Session.post")
    session = mocked_class.return_value
    yield session


@pytest.fixture
def mock_service(mock_post):
    service = CivicaPaymentQueryService(TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS, "application_reference")
    yield service


def test_civica_payment_query_service_query_payment_happy_path(mocker, mock_service):
    body = mock_service._build_payment_query_envelope()
    mocker.patch("common.services.civica_payment_query_service.BytesIO", return_value=body)

    mock_service.query_payment()

    mock_service.session.post.assert_called_with(
        url=TEST_CIVICA_PAYMENT_ACCOUNT_DETAILS.payment_verify_url,
        data=body,
        timeout=30,
    )


# TODO do we care about the error body being returned, if it's present?
#  there is a logged/audited error so maybe... => not audited, logged as a warning
def test_civica_payment_query_service_query_payment_error_body_received(mock_post, mocker):
    pass


def test_civica_payment_query_service_query_payment_no_body_received():
    pass


def test_query_payment_raises_error_non_200_response(mock_service):
    response = requests.Response()
    response.status_code = 500
    mock_service.session.post.return_value = response

    with pytest.raises(CivicaPaymentQueryException):
        mock_service.query_payment()


def test_civica_payment_query_builds_correct_query_message(mock_service):
    message = mock_service._build_payment_query_envelope()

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


def test_civica_payment_query_service_has_correct_session(mock_service):
    session = mock_service.session

    prepared_session = session.prepare_request(requests.Request("POST", "https://example.test/service"))

    assert session.headers["Content-Type"] == "text/xml"
    assert session.headers["SOAPAction"] == "http://tempuri.org/QueryPayments/Service1/Query"

    expected_basic = f"Basic {base64.b64encode(b'username:password').decode()}"
    assert prepared_session.headers["Authorization"] == expected_basic

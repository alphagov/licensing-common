import base64
from dataclasses import dataclass
from xml.etree import ElementTree as ET

import requests
from django.template.loader import render_to_string

from common.models.authority_payment_account import CivicaPaymentAccountDetails

NAMESPACES = {
    "soap": "http://schemas.xmlsoap.org/soap/envelope/",
    "svc": "http://tempuri.org/QueryPayments/Service1",
    "epay": "http://altsql71/XMLSchema/epayments/standard",
}


@dataclass
class PaymentAccountDetail:
    pass


# TODO Question, can the civica query service, form, and response handling be smashed into one obj/service?
#   Payment provider base obj with a form method, method to verify payment/handle the response,
#   each individual payment providers are a concrete implementation.
#   How does that work with the background processing jobs, should it have the whole obj, only needs to query...?

# TODO takes in a payment account => takes Civica specific payment account, uses to set url, auth headers,

# TODO questions around DTO,
#  scala app has PaymentAccountDetail with almost all of the same fields as the AuthorityPaymentAccount
#  Create methods on AuthorityPaymentAccount for each provider to exposure the necessary credentials and fields needed?


# TODO question around session.close(), retry on adapter, calling/creating this obj in loop in background/scheduled job.
class CivicaPaymentQueryService:
    def __init__(self, payment_account_details: CivicaPaymentAccountDetails):
        self.payment_account_details = payment_account_details

    def build_session(self):
        session = requests.Session()
        session.headers.update(
            {"Content-Type": "text/xml", "SOAPAction": "http://tempuri.org/QueryPayments/Service1/Query"}
        )
        if self.payment_account_details.auth_password and self.payment_account_details.auth_username:
            session.auth = (self.payment_account_details.auth_username, self.payment_account_details.auth_password)

        return session

    @staticmethod
    def build_payment_query_envelope(merchant_id: str, application_reference: str):

        return render_to_string(
            "common/civica_payment_query_soap_request.xml",
            {"merchant_id": merchant_id, "application_reference": application_reference},
        )


def test_civica_payment_query_builds_correct_message():
    message = CivicaPaymentQueryService.build_payment_query_envelope("merchant_id", "application_reference")

    root = ET.fromstring(message)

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
    civica_payment_account_details = CivicaPaymentAccountDetails(
        auth_username="username",
        auth_password="password",
    )

    session = CivicaPaymentQueryService(civica_payment_account_details).build_session()

    prepared_session = session.prepare_request(requests.Request("POST", "https://example.test/service"))

    assert session.headers["Content-Type"] == "text/xml"
    assert session.headers["SOAPAction"] == "http://tempuri.org/QueryPayments/Service1/Query"

    expected_basic = f"Basic {base64.b64encode(b'username:password').decode()}"
    assert prepared_session.headers["Authorization"] == expected_basic

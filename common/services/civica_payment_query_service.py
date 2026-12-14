from io import BytesIO

import requests
from django.template.loader import render_to_string

from common.models.authority_payment_account import CivicaPaymentAccountDetails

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
    def __init__(self, payment_account_details: CivicaPaymentAccountDetails, application_reference: str):
        self.payment_account_details = payment_account_details
        self.application_reference = application_reference
        self.session = self.build_session()

    def query_payment(self):

        request_envelope = self.build_payment_query_envelope()
        self.session.post(url=self.payment_account_details.payment_verify_url, data=request_envelope)

    def build_session(self):
        session = requests.Session()
        session.headers.update(
            {"Content-Type": "text/xml", "SOAPAction": "http://tempuri.org/QueryPayments/Service1/Query"}
        )
        if self.payment_account_details.auth_password and self.payment_account_details.auth_username:
            session.auth = (self.payment_account_details.auth_username, self.payment_account_details.auth_password)

        return session

    def build_payment_query_envelope(self) -> BytesIO:

        return BytesIO(
            render_to_string(
                "common/civica_payment_query_soap_request.xml",
                {
                    "merchant_id": self.payment_account_details.merchant_id,
                    "application_reference": self.application_reference,
                },
            ).encode("utf-8")
        )

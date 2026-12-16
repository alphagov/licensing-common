import logging
from io import BytesIO

import requests
from django.template.loader import render_to_string
from requests import HTTPError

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

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class CivicaPaymentQueryService:
    def __init__(self, payment_account_details: CivicaPaymentAccountDetails, application_reference: str):
        self.payment_account_details = payment_account_details
        self.application_reference = application_reference
        self.session = self._build_session()

    def query_payment(self):
        try:
            request_envelope = self._build_payment_query_envelope()

            logger.info("Sending payment query request to Civica")
            response = self.session.post(
                url=self.payment_account_details.payment_verify_url, data=request_envelope, timeout=30
            )

            response.raise_for_status()

            return self._parse_response(response.content)
        #     TODO get error body if it exists...? return that?
        except HTTPError as e:
            logger.error(
                "Failed to query Civica for payment status for %s, received a %s",
                self.application_reference,
                e.response.status_code,
            )
            raise CivicaPaymentQueryException("Payment verify request failed") from e

    def _build_session(self):
        session = requests.Session()
        session.headers.update(
            {"Content-Type": "text/xml", "SOAPAction": "http://tempuri.org/QueryPayments/Service1/Query"}
        )
        if self.payment_account_details.auth_password and self.payment_account_details.auth_username:
            session.auth = (self.payment_account_details.auth_username, self.payment_account_details.auth_password)

        return session

    def _build_payment_query_envelope(self) -> BytesIO:
        logger.info("Building request envelope")
        return BytesIO(
            render_to_string(
                "common/civica_payment_query_soap_request.xml",
                {
                    "merchant_id": self.payment_account_details.merchant_id,
                    "application_reference": self.application_reference,
                },
            ).encode("utf-8")
        )

    def _parse_response(self, response):
        pass


class CivicaPaymentQueryException(Exception):
    pass

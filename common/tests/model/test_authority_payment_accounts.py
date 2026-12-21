import pytest
from bson import ObjectId
from django.core.exceptions import ValidationError

from common.enums.payment_providers import PaymentProviders
from common.models.authority import Authority
from common.models.authority_payment_account import (
    AccessPaySuiteAcceptedPaymentType,
    AuthorityPaymentAccount,
    PaymentAccount,
)
from common.tests.conftest import TEST_PAYMENT_ACCOUNT

AUTHORITY = Authority(url_slug="test-url-slug")


def test_valid_authority_payment_account_with_civica():

    authority_payment_account = AuthorityPaymentAccount(
        authority_url_slug=AUTHORITY,
        payment_provider=PaymentProviders.CIVICA,
        accounts=[
            PaymentAccount(
                name="test",
                provider_specific_code_A="test",
                provider_specific_code_B="test",
                provider_specific_code_C="test",
                provider_specific_code_D="test",
                account_id=ObjectId(),
            )
        ],
        merchant_id="test",
        provider_shared_secret="test",
        provider_shared_post_salt="test",
        payment_form_url="test",
        civica_payment_verify_url="test",
        use_icon_security=False,
        icon_security_auth_username="test",
        icon_security_auth_password="test",
        payment_security_domain="test",
        basic_auth_username="test",
        basic_auth_password="test",
        mac_secret_key="test",
        callback_override_url="test",
        send_test_payment=False,
        access_pay_suite_accepted_cards=AccessPaySuiteAcceptedPaymentType(),
        worldpay_md5_shared_secret="test",
    )
    authority_payment_account.clean_fields(exclude=["authority_url_slug"])
    authority_payment_account.clean()


def test_valid_authority_payment_account_without_civica():
    authority_payment_account = AuthorityPaymentAccount(
        authority_url_slug=AUTHORITY,
        payment_provider=PaymentProviders.NORTHGATE,
        accounts=[
            PaymentAccount(
                name="test",
                provider_specific_code_A="test",
                provider_specific_code_B="test",
                provider_specific_code_C="test",
                provider_specific_code_D="test",
                account_id=ObjectId(),
            )
        ],
        merchant_id="test",
        provider_shared_secret="test",
        provider_shared_post_salt="test",
        mac_secret_key="test",
        callback_override_url="test",
        send_test_payment=False,
        access_pay_suite_accepted_cards=AccessPaySuiteAcceptedPaymentType(),
        worldpay_md5_shared_secret="test",
    )
    authority_payment_account.clean_fields(exclude=["authority_url_slug"])
    authority_payment_account.clean()


def test_invalid_payment_provider():
    expected_error_message = "'test' is not a valid payment provider."
    with pytest.raises(ValidationError) as e:
        invalid_payment_provider = AuthorityPaymentAccount(payment_provider="test")
        invalid_payment_provider.clean_fields()
    assert expected_error_message in e.value.message_dict["payment_provider"]


def test_authority_payment_account_id_returns_url_slug():
    authority_payment_account = AuthorityPaymentAccount(
        authority_url_slug=AUTHORITY,
        payment_provider=PaymentProviders.NORTHGATE,
        accounts=[],
        merchant_id="test",
        provider_shared_secret="test",
        provider_shared_post_salt="test",
        mac_secret_key="test",
        callback_override_url="test",
        send_test_payment=False,
        access_pay_suite_accepted_cards=AccessPaySuiteAcceptedPaymentType(),
        worldpay_md5_shared_secret="test",
    )
    authority_payment_account.clean_fields(exclude=["authority_url_slug"])
    authority_payment_account.clean()

    assert authority_payment_account.id == AUTHORITY.url_slug

    @pytest.mark.parametrize(
        ("payment_provider", "expected_params"),
        [
            pytest.param(
                PaymentProviders.WORLDPAY.value,
                {"acctId": TEST_PAYMENT_ACCOUNT.provider_specific_code_A},
                id="worldpay",
            ),
            pytest.param(
                PaymentProviders.NORTHGATE.value,
                {
                    "fundCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_A,
                    "generalLedgerCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_B,
                },
                id="northgate",
            ),
            pytest.param(
                PaymentProviders.ACCESS_PAYSUITE.value,
                {
                    "merchantCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_A,
                    "fundCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_B,
                    "fundCodeDescription": TEST_PAYMENT_ACCOUNT.provider_specific_code_D or TEST_PAYMENT_ACCOUNT.name,
                    "generalLedgerCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_C,
                },
                id="access_paysuite",
            ),
            pytest.param(
                PaymentProviders.CIVICA.value,
                {
                    "generalLedgerCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_A,
                    "fundCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_C,
                    "vatCode": TEST_PAYMENT_ACCOUNT.provider_specific_code_D,
                },
                id="civica",
            ),
        ],
    )
    def test_build_provider_params(payment_provider, expected_params):
        authority_payment_account = AuthorityPaymentAccount(
            payment_provider=payment_provider,
            accounts=[TEST_PAYMENT_ACCOUNT],
        )
        assert authority_payment_account.build_provider_params(TEST_PAYMENT_ACCOUNT) == expected_params

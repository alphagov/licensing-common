import logging

import bson
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import DatabaseError, models
from django_mongodb_backend.fields import EmbeddedModelArrayField, EmbeddedModelField, ObjectIdField
from django_mongodb_backend.models import EmbeddedModel

from common.enums.payment_providers import PaymentProviders
from common.models.shared_models import PaymentAccount

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class AccessPaySuiteAcceptedPaymentType(EmbeddedModel):
    visa = models.BooleanField(db_column="visa", default=False)
    debit = models.BooleanField(db_column="delt", default=False)
    mastercard = models.BooleanField(db_column="mcrd", default=False)
    maestro = models.BooleanField(db_column="msto", default=False)
    electron = models.BooleanField(db_column="elec", default=False)
    mail_or_telephone_order = models.BooleanField(db_column="moto", default=False)


class AuthorityPaymentAccount(models.Model):
    _id = ObjectIdField(default=bson.ObjectId, unique=True, editable=False, primary_key=True)
    authority_url_slug = models.OneToOneField(
        "Authority",
        to_field="url_slug",
        db_column="authorityUrlSlug",
        related_name="payment_account",
        on_delete=models.DO_NOTHING,
    )
    payment_provider = models.CharField(
        db_column="paymentProvider",
        max_length=255,
        choices=[(tag.value, tag.name) for tag in PaymentProviders],
        error_messages={"invalid_choice": "'%(value)s' is not a valid payment provider."},
    )
    accounts = EmbeddedModelArrayField(PaymentAccount, db_column="accounts", default=list, blank=True, null=True)
    merchant_id = models.CharField(db_column="merchantId", max_length=255)
    provider_shared_secret = models.CharField(db_column="providerSharedSecret", max_length=255, blank=True)
    provider_shared_post_salt = models.CharField(db_column="providerSharedPostSalt", max_length=255, blank=True)
    payment_form_url = models.CharField(db_column="paymentUrl", max_length=255, blank=True)
    civica_payment_verify_url = models.CharField(db_column="paymentVerifyUrl", max_length=255, blank=True)
    use_icon_security = models.BooleanField(db_column="useIconSecurity", default=False, blank=True)
    icon_security_auth_username = models.CharField(db_column="paymentUserName", max_length=255, blank=True)
    icon_security_auth_password = models.CharField(db_column="paymentPassword", max_length=255, blank=True)
    payment_security_domain = models.CharField(db_column="paymentSecurityDomain", max_length=255, blank=True)
    basic_auth_username = models.CharField(db_column="username2", max_length=255, blank=True)
    basic_auth_password = models.CharField(db_column="password2", max_length=255, blank=True)
    mac_secret_key = models.CharField(db_column="macSecretKey", max_length=255, blank=True)
    callback_override_url = models.CharField(db_column="callbackOverride", max_length=255, blank=True)
    send_test_payment = models.BooleanField(db_column="sendTestPayment", default=False, blank=True)
    access_pay_suite_accepted_cards = EmbeddedModelField(
        AccessPaySuiteAcceptedPaymentType, db_column="accessPaySuiteAcceptedCards", blank=True
    )
    worldpay_md5_shared_secret = models.CharField(db_column="worldpayMd5SharedSecret", max_length=255, blank=True)

    class Meta:
        db_table = "paymentAccounts"
        managed = False

    def __str__(self):
        return f"{self.authority_url_slug_id}"

    @property
    def id(self):
        return self.authority_url_slug_id

    @staticmethod
    def get_authority_payment_account_by_authority(authority_slug: str) -> AuthorityPaymentAccount:
        try:
            authority_payment_account = AuthorityPaymentAccount.objects.get(authority_url_slug_id=authority_slug)
            authority_payment_account.clean_fields()
            return authority_payment_account
        except AuthorityPaymentAccount.DoesNotExist as e:
            logger.error(e)
            raise ObjectDoesNotExist(
                f"AuthorityPaymentAccount does not exist for authority: {authority_slug}"
            ) from None
        except ValidationError as e:
            logger.error(e)
            raise
        except DatabaseError as e:
            logger.error(e)
            raise

    def build_provider_params(self, account):
        provider_params = {
            PaymentProviders.WORLDPAY.value.lower(): {"acctId": account.provider_specific_code_A},
            PaymentProviders.NORTHGATE.value.lower(): {
                "fundCode": account.provider_specific_code_A,
                "generalLedgerCode": account.provider_specific_code_B,
            },
            PaymentProviders.ACCESS_PAYSUITE.value.lower(): {
                "merchantCode": account.provider_specific_code_A,
                "fundCode": account.provider_specific_code_B,
                "fundCodeDescription": account.provider_specific_code_D or account.name,
                "generalLedgerCode": account.provider_specific_code_C,
            },
            PaymentProviders.CIVICA.value.lower(): {
                "generalLedgerCode": account.provider_specific_code_A,
                "fundCode": account.provider_specific_code_C,
                "vatCode": account.provider_specific_code_D,
            },
        }
        return provider_params.get(self.payment_provider.strip().lower())

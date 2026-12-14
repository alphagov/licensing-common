from dataclasses import dataclass

import bson
from django.db import models
from django_mongodb_backend.fields import EmbeddedModelArrayField, EmbeddedModelField, ObjectIdField
from django_mongodb_backend.models import EmbeddedModel

from common.enums.payment_providers import PaymentProviders
from common.models.shared_models import PaymentAccount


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
    provider_shared_secret = models.CharField(db_column="providerSharedSecret", max_length=255)
    provider_shared_post_salt = models.CharField(db_column="providerSharedPostSalt", max_length=255, blank=True)
    civica_payment_form_url = models.CharField(db_column="paymentUrl", max_length=255, blank=True)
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

    def payment_account_details(self):
        payment_account_details = {
            PaymentProviders.CIVICA: CivicaPaymentAccountDetails(
                auth_username=self.basic_auth_username,
                auth_password=self.basic_auth_password,
                payment_form_url=self.payment_form_url,
                payment_verify_url=self.payment_verify_url,
            )
        }
        return payment_account_details.get(self.payment_provider)


@dataclass
class CivicaPaymentAccountDetails:
    auth_username: str
    auth_password: str
    # payment_form_url: str
    payment_verify_url: str
    merchant_id: str

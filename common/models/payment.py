import logging
from typing import TYPE_CHECKING

import bson
from django.core.exceptions import ValidationError
from django.db import models
from django.db import DatabaseError
from django.utils.timezone import now
from django_mongodb_backend.fields import EmbeddedModelField, ObjectIdField
from django_mongodb_backend.models import EmbeddedModel

from common.enums.payment_providers import PaymentProviders
from common.enums.payment_status import PaymentStatuses
from common.models.shared_models import PaymentAmount

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class PaymentStatus(EmbeddedModel):
    status = models.CharField(
        max_length=255,
        choices=[(tag.value, tag.name) for tag in PaymentStatuses],
        error_messages={"invalid_choice": "Payment status %(value)s is not a valid payment status"},
        primary_key=True,
    )


def object_id_to_string():
    return str(bson.ObjectId())


class Payment(models.Model):
    _id = ObjectIdField(default=bson.ObjectId, unique=True, editable=False, primary_key=True)
    payment_id = models.CharField(db_column="id", default=object_id_to_string, editable=False)
    application_reference = models.CharField(db_column="applicationReference", max_length=255, unique=True)
    amount = EmbeddedModelField(PaymentAmount, default=PaymentAmount)
    payment_account_id = models.CharField(db_column="paymentAccountId", max_length=255)
    payment_provider = models.CharField(
        db_column="paymentProvider",
        max_length=255,
        choices=[(tag.value, tag.name) for tag in PaymentProviders],
        error_messages={"invalid_choice": "Payment provider %(value)s is not supported"},
    )
    payment_parameters = models.JSONField(db_column="paymentParameters", default=dict, blank=True)
    payment_status = EmbeddedModelField(PaymentStatus, db_column="status")
    amount_paid_in_pence = models.IntegerField(db_column="paidAmountInPence", blank=True, null=True)
    receipt = models.CharField(db_column="receipt", max_length=255, blank=True)
    transaction_id = models.CharField(db_column="providerTransactionId", max_length=255, blank=True)
    error_details = models.CharField(db_column="errorDetails", max_length=255, blank=True)
    request_url = models.CharField(db_column="requestUrl", max_length=255, default="")
    callback_url = models.CharField(db_column="callbackUrl", max_length=255)
    is_test = models.BooleanField(db_column="isTest", default=False)
    created_at = models.DateTimeField(db_column="createdAt", default=now)
    civica_payment_query_check_count = models.IntegerField(db_column="queryPaymentCheckCount", default=0)

    class Meta:
        db_table = "payments"
        managed = False

    def __str__(self):
        return self.payment_id

    if TYPE_CHECKING:
        amount: PaymentAmount
        payment_status: PaymentStatus

    def create_payment(
        self,
        application_ref: str,
        amount: PaymentAmount,
        payment_account_id: str,
        payment_provider: str,
        payment_params: dict,
        callback_url: str,
        send_test_payment: bool,
    ):
        try:
            payment, created = Payment.objects.get_or_create(
                application_reference=application_ref,
                defaults={
                    "amount": amount,
                    "payment_account_id": payment_account_id,
                    "payment_provider": payment_provider,
                    "payment_parameters": payment_params,
                    "payment_status": PaymentStatus(PaymentStatuses.CREATED.value),
                    "request_url": "",
                    "callback_url": callback_url,
                    "is_test": send_test_payment,
                    "civica_payment_query_check_count": 0,
                },
            )
            return payment
        except ValidationError as e:
            logger.error(e)
            raise
        except DatabaseError as e:
            logger.error(e)
            raise
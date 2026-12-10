import logging
from enum import StrEnum

import bson
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django_mongodb_backend.fields import ObjectIdField

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class AptoStatuses(StrEnum):
    AVAILABLE = "available"
    DOWNLOAD_ONLY = "onlyForDownload"
    NOT_AVAILABLE = "notAvailable"

class AptoStatusCheck(models.Model):
    _id = ObjectIdField(default=bson.ObjectId, unique=True, editable=False, primary_key=True)
    key = models.CharField(max_length=255, unique=True)
    value = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "settings"
        managed = False

    def __str__(self):
        return f"{self.key}"

    @property
    def id(self):
        return self.key


    @staticmethod
    def is_pdf_form_available_for_download() -> bool:
        logger.info("Checking APTO status to download PDF form")
        status = AptoStatusCheck.objects.get(key="aptoStatus")
        return status == AptoStatuses.AVAILABLE or status == AptoStatuses.DOWNLOAD_ONLY

    @staticmethod
    def is_available_to_process_pdf_form() -> bool:
        logger.info("Checking APTO status to process PDF form")
        status = AptoStatusCheck.objects.get(key="aptoStatus")
        return status == AptoStatuses.AVAILABLE

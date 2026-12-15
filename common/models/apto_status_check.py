import logging
from enum import StrEnum

import bson
from django.db import models
from django_mongodb_backend.fields import ObjectIdField

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class AptoStatuses(StrEnum):
    """
    Represents the three possible APTO statuses held in the settings table.
    DOWNLOAD_ONLY: The APTO PDF service is available to provide the PDF forms
                    for the citizen user to download and fill out.
    AVAILABLE: The APTO PDF service is available to provide the PDF forms
                for the citizen user to download and fill out, and to flatten uploaded PDF forms
    NOT_AVAILABLE: The APTO PDF service is not available for either.
    """
    AVAILABLE = "available"
    DOWNLOAD_ONLY = "onlyForDownload"
    NOT_AVAILABLE = "notAvailable"


class AptoStatusCheck(models.Model):
    """
    Represents the status of the APTO PDF service.

    The table, settings, this model relates to has one entry, aptoStatus.
    It is used to ascertain what services are available for the APTO PDF service at a given time.
    """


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
        """
        :return: bool Whether the APTO PDF service is available to provide the PDF forms
        """
        logger.info("Checking APTO status to download PDF form")
        status = AptoStatusCheck.objects.get(key="aptoStatus")
        return status.value == AptoStatuses.AVAILABLE or status.value == AptoStatuses.DOWNLOAD_ONLY

    @staticmethod
    def is_available_to_flatten_pdf_forms() -> bool:
        """
        :return: bool Whether the APTO PDF service is available to 'flatten' uploaded PDF forms
        """
        logger.info("Checking APTO status to process PDF form")
        status = AptoStatusCheck.objects.get(key="aptoStatus")
        return status.value == AptoStatuses.AVAILABLE

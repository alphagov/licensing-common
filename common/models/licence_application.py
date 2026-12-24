import datetime
import logging
from dataclasses import dataclass

import bson
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, connection, models
from django.utils.timezone import now
from django_mongodb_backend.fields import EmbeddedModelArrayField, EmbeddedModelField, ObjectIdField
from django_mongodb_backend.models import EmbeddedModel
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from common.enums.interaction_id_codes import InteractionIdCodes
from common.enums.virus_check_status import VirusCheckStatus
from common.models.authority import Authority
from common.models.interaction_customisation import Customisation
from common.models.licence import Licence, LicenceInteraction
from common.models.shared_models import PaymentAmount, SupportingDocumentDefinition

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


@dataclass
class Application:
    files: dict[str, SimpleUploadedFile]
    email: str
    authority: Authority
    licence: Licence
    customisation: Customisation
    interaction: LicenceInteraction
    are_supporting_documents_online: bool


class SupportingDocument(EmbeddedModel):
    file_name = models.CharField(db_column="filename", max_length=255, blank=True)
    stream = models.BinaryField(null=True, blank=True)
    definition = EmbeddedModelField(SupportingDocumentDefinition)
    _id = models.CharField(db_column="_id", max_length=255, blank=True)
    virus_check_status = models.CharField(
        db_column="virusCheckStatus",
        max_length=255,
        choices=[(tag.value, tag.name) for tag in VirusCheckStatus],
        default=VirusCheckStatus.CLEAN.value,
        error_messages={"invalid_choice": "'%(value)s' is not a valid virus check status."},
    )

    @property
    def is_virus_detected_in_file(self) -> bool:
        return self.virus_check_status == VirusCheckStatus.FOUND_VIRUS.value


class Service(EmbeddedModel):
    licence_code = models.CharField(db_column="licenceCode", max_length=255)
    interaction_id = models.IntegerField(
        db_column="lgilId",
        choices=[(tag.value, tag.name) for tag in InteractionIdCodes],
        default=InteractionIdCodes.APPLY.value,
        error_messages={"invalid_choice": "'%(value)s' is not a valid Interaction Id."},
    )
    interaction_sub_id = models.IntegerField(db_column="lgilSubId")


class ApplicationStatus(EmbeddedModel):
    is_data_available = models.BooleanField(db_column="isDataAvailable", default=False)
    is_being_processed = models.BooleanField(db_column="isBeingProcessed", default=False)
    is_processed = models.BooleanField(db_column="successfullyProcessed", default=False)
    collected_by_authority = models.BooleanField(db_column="isCollectedByAuthority", default=False)
    collection_date = models.DateTimeField(db_column="collectionDate", blank=True, null=True)
    is_expired = models.BooleanField(db_column="isExpired", default=False)
    expiry_date = models.DateTimeField(db_column="expiryDate", blank=True, null=True)
    process_attempt_count = models.IntegerField(db_column="processAttemptCount", blank=True, null=True)
    process_start_date = models.DateTimeField(db_column="processStartDate", blank=True, null=True)
    is_downloaded = models.BooleanField(db_column="isDownloaded", default=False)
    download_date = models.DateTimeField(db_column="downloadDate", blank=True, null=True)
    is_visible_to_authorities = models.BooleanField(db_column="isVisibleToAuthorities", default=False)


class LicenceApplication(models.Model):
    _id = ObjectIdField(default=bson.ObjectId, unique=True, editable=False, primary_key=True)
    applicant_email = models.EmailField(db_column="applicantEmail", default="", max_length=255, blank=True)
    authority = models.CharField(db_column="authority", max_length=255, default="", blank=True)
    licence = models.CharField(db_column="licence", max_length=255, default="", blank=True)
    has_supporting_documents_online = models.BooleanField(db_column="supportingDocumentsOnline", default=False)
    application_pdf = EmbeddedModelField(SupportingDocument, db_column="applicationDocument")
    service = EmbeddedModelField(Service, db_column="service", blank=True)
    application_date = models.DateTimeField(db_column="applicationDate", blank=True, default=now)
    supporting_documents = EmbeddedModelArrayField(
        SupportingDocument, db_column="applicationDocuments", default=list, blank=True
    )
    application_status = EmbeddedModelField(ApplicationStatus, db_column="status")
    extracted_application_data = models.TextField(db_column="applicationData", default="", blank=True)
    application_reference_number = models.CharField(
        db_column="applicationRefNo", max_length=255, default="", blank=True
    )
    authority_application_reference = models.CharField(db_column="authorityAppReference", max_length=255, blank=True)
    expected_processing_date = models.DateTimeField(db_column="expectedProcessingDate", blank=True)
    has_tacit_consent = models.BooleanField(db_column="tacitConsent", default=False)
    required_payment_amount = EmbeddedModelField(PaymentAmount, db_column="requiredPaymentAmount", blank=True)
    is_fee_required = models.BooleanField(db_column="isFeeRequired", default=False)
    has_variable_fee = models.BooleanField(db_column="isVariableFee", default=False)
    payment_reference_id = models.CharField(db_column="paymentReferenceId", max_length=255, blank=True)
    application_form_metadata = models.JSONField(db_column="applicationMainForm", default=dict, blank=True)
    collected_by = models.EmailField(db_column="collectedBy", max_length=255, blank=True)
    under_process_by = models.EmailField(db_column="underProcessBy", max_length=255, blank=True)

    class Meta:
        db_table = "applications"
        managed = False

    def __str__(self):
        return f"{self._id}"

    """
    This counter repository is only called when creating a new licence application object.

    It is used to set the, in conjunction with the authority slug of the authority the licence application is for,
    licence application application reference number attribute.

    The application reference number is used down stream for the following:
       - in a querystring for endpoints that query licence application process and status, and whether payment is due.
       - in the case of a due payment, the creation of unique transaction id for access paysuite.
    """

    @staticmethod
    def get_application_from_id(application_id: str) -> Application:
        try:
            application = LicenceApplication.objects.get(application_reference_number=application_id)
            application.clean_fields()
            return application
        except ValidationError as e:
            logger.error("Failed to validate LicenceApplication")
            logger.error(e)
            raise
        except DatabaseError as e:
            logger.error(e)
            raise

    @staticmethod
    def create_new_licence_application(
        application_submission: Application,
        application_document: SupportingDocument,
        supporting_documents: list[SupportingDocument],
        expected_processing_date: datetime.date,
        fee: int | None,
        application_status: ApplicationStatus,
        extracted_application_data: str = "",
    ) -> str:
        try:
            count = LicenceApplication._get_next_count()
            logger.info(
                "Creating new licence application entry %s-%s", application_submission.authority.url_slug, count
            )

            service = Service(
                licence_code=application_submission.licence.licence_code,
                interaction_id=application_submission.interaction.interaction_id,
                interaction_sub_id=application_submission.interaction.interaction_sub_id,
            )

            new_application_entry = LicenceApplication(
                applicant_email=application_submission.email,
                authority=application_submission.authority.url_slug,
                application_reference_number=f"{application_submission.authority.url_slug}-{count}",
                licence=application_submission.licence.url_slug,
                has_supporting_documents_online=application_submission.are_supporting_documents_online,
                application_pdf=application_document,
                service=service,
                has_tacit_consent=application_submission.customisation.has_tacit_consent,
                is_fee_required=application_submission.customisation.is_fee_required,
                required_payment_amount=PaymentAmount(pence=fee) if fee else PaymentAmount(),
                supporting_documents=supporting_documents,
                has_variable_fee=application_submission.customisation.is_variable_fee,
                application_status=application_status,
                expected_processing_date=expected_processing_date,
                extracted_application_data=extracted_application_data,
            )

            new_application_entry.full_clean()
            new_application_entry.save()

            return new_application_entry.application_reference_number
        except ValidationError as e:
            logger.error(
                "Failed to create new licence application entry %s, validation error: %s",
                new_application_entry.application_reference_number,
                e,
            )
            raise
        except DatabaseError as e:
            # Could get a DB from counters here and then we would not have created the licence application obj yet
            # This would lead to NameError exception I imagine
            logger.error(
                "Failed to create new licence application entry %s, database error: %s",
                new_application_entry.application_reference_number,
                e,
            )
            raise

    @staticmethod
    def _get_next_count() -> int:
        try:
            coll = connection.get_collection("counters")
            doc = coll.find_one_and_update(
                {"counterName": "applicationCounter"},
                {"$inc": {"nextId": 1}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
                projection={"nextId": 1},
            )
            return int(doc["nextId"])
        except PyMongoError as e:
            logger.error("Failed to get counter")
            raise DatabaseError("Failed to get counter") from e

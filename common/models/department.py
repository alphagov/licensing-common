import logging

import bson
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import DatabaseError, models
from django_mongodb_backend.fields import ObjectIdField

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class Department(models.Model):
    _id = ObjectIdField(default=bson.ObjectId, unique=True, editable=False, primary_key=True)
    authority_slug = models.CharField(default="", max_length=255, blank=True, db_column="authoritySlug")
    name = models.CharField(default="", max_length=255, blank=True, db_column="name")
    helpline_phone_number = models.CharField(default="", max_length=255, blank=True, db_column="helpPhone")
    helpline_email_address = models.EmailField(default="", max_length=255, blank=True, db_column="helpEmail")
    address_line_1 = models.CharField(default="", max_length=255, blank=True, db_column="line1")
    address_line_2 = models.CharField(default="", max_length=255, blank=True, db_column="line2")
    address_line_3 = models.CharField(default="", max_length=255, blank=True, db_column="line3")
    address_line_4 = models.CharField(default="", max_length=255, blank=True, db_column="line4")
    postcode = models.CharField(default="", max_length=255, blank=True, db_column="postcode")
    notification_email_address = models.EmailField(
        default="", max_length=255, blank=True, db_column="notificationEmail"
    )
    default_privacy_notice_url = models.CharField(max_length=255, blank=True, db_column="defaultPrivacyNoticeUrl")

    class Meta:
        db_table = "departments"
        managed = False

    def __str__(self):
        return f"{self.name}"

    @staticmethod
    def get_department_from_authority_slug(authority_slug) -> Department:
        try:
            department = Department.objects.get(authority_slug=authority_slug)
            department.clean_fields()
            return department
        except ValidationError as e:
            logger.error(e)
            raise
        except DatabaseError as e:
            logger.error(e)
            raise

    @staticmethod
    def get_department_by_id(department_id) -> Department:
        try:
            department = Department.objects.get(_id=department_id)
            department.clean_fields()
            return department
        except Department.DoesNotExist as e:
            logger.error(e)
            raise ObjectDoesNotExist("Department not found") from e

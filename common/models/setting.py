import bson
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django_mongodb_backend.fields import ObjectIdField


class Setting(models.Model):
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

    def get_setting(self, key):
        try:
            setting = self.model.objects.get(key=key)
            return setting
        except self.model.DoesNotExist as e:
            raise ObjectDoesNotExist("Settings not found") from e


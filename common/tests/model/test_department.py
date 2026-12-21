import pytest
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import DatabaseError

from common.models.department import Department
from common.tests.conftest import TEST_DEPARTMENT, TEST_OBJECT_ID


@pytest.fixture
def mock_get(mocker):
    yield mocker.patch.object(Department.objects, "get")


def test_get_department_from_authority_slug_calls_database_with_correct_method_and_args(mock_get):
    Department.get_department_from_authority_slug("test-authority")

    mock_get.assert_called_once_with(authority_slug="test-authority")


def test_get_department_from_authority_slug_throws_validation_error(mock_get, mocker):
    mock_get.return_value = TEST_DEPARTMENT
    mocker.patch.object(TEST_DEPARTMENT, "clean_fields", side_effect=ValidationError("field error"))

    with pytest.raises(ValidationError):
        Department.get_department_from_authority_slug("test-authority")


def test_get_department_from_authority_slug_throws_database_error(mock_get, mocker):
    mock_get.side_effect = DatabaseError()

    with pytest.raises(DatabaseError):
        Department.get_department_from_authority_slug("test-authority")


def test_get_department_by_id_calls_database_with_correct_method_and_args(mocker, mock_get):
    Department.get_department_by_id(TEST_OBJECT_ID)

    mock_get.assert_called_once_with(_id=TEST_OBJECT_ID)


def test_get_department_by_id_throws_object_does_not_exist_error_when_missing(mock_get, mocker):
    mock_get.side_effect = Department.DoesNotExist()

    with pytest.raises(ObjectDoesNotExist):
        Department.get_department_by_id(TEST_OBJECT_ID)


def test_get_department_by_id_throws_database_error(mock_get, mocker):
    mock_get.side_effect = DatabaseError()

    with pytest.raises(DatabaseError):
        Department.get_department_by_id(TEST_OBJECT_ID)

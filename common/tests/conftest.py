import pytest
from bson import ObjectId
from django.db.models import Model
from django.forms.models import model_to_dict

from common.enums.countries import Countries
from common.models.authority import Authority, ContactInformation, LicenceDetail
from common.models.department import Department
from common.models.shared_models import PaymentAccount

TEST_OBJECT_ID = ObjectId("50c8520393867870cb0d775f")
TEST_LICENCE_CODE = "1234-5-6"


@pytest.fixture
def db_tracker():
    class DBTracker:
        def __init__(self):
            self.created_ids = set()
            self.original_state = {}

        def register_created(self, record_id):
            self.created_ids.add(record_id)

        def register_updated(self, record_id, original_data):
            self.original_state[record_id] = original_data

    yield DBTracker()


@pytest.fixture
def db_cleanup():
    def _cleanup(model: Model, created_ids: set | None = None, original_state: dict | None = None):
        if created_ids is None:
            created_ids = set()

        if original_state is None:
            original_state = {}

        for record_id in created_ids:
            object_to_delete = model.objects.get(pk=record_id)
            object_to_delete.delete()

        for record_id, original_data in original_state.items():
            if record_id not in created_ids:
                data = model_to_dict(original_data)
                model.objects.filter(pk=record_id).update(**data)

    yield _cleanup


TEST_PAYMENT_ACCOUNT = PaymentAccount(
    name="Test Payment Account",
    provider_specific_code_A="CODE_A",
    provider_specific_code_B="CODE_B",
    provider_specific_code_C="CODE_C",
    provider_specific_code_D="CODE_D",
    account_id=TEST_OBJECT_ID,
)


TEST_LICENCE_DETAIL = LicenceDetail(
    licence_code=TEST_LICENCE_CODE,
    offered_by_authority=True,
    using_gov_uk=True,
    authority_url="https://test-authority.com",
)


TEST_AUTHORITY = Authority(
    _id=TEST_OBJECT_ID,
    name="Test Authority",
    url_slug="test-authority",
    full_name="Test Authority Full Name",
    agency_id=1,
    countries=[Countries.ENGLAND, Countries.WALES],
    licence_details=[TEST_LICENCE_DETAIL],
    authority_url="https://test-authority.com",
    contact_details=ContactInformation(
        line_one="A building",
        line_two="A street",
        line_three="A line three",
        city="London",
        phone_number="01234 567 890",
        post_code="a12 21a",
        email="anauthorityemail@gov.uk",
    ),
)


TEST_DEPARTMENT = Department(
    _id=TEST_OBJECT_ID,
    authority_slug=TEST_AUTHORITY.url_slug,
    name="Test Department",
    helpline_phone_number=TEST_AUTHORITY.contact_details.phone_number,
    helpline_email_address=TEST_AUTHORITY.contact_details.email,
    address_line_1=TEST_AUTHORITY.contact_details.line_one,
    address_line_2=TEST_AUTHORITY.contact_details.line_two,
    address_line_3=TEST_AUTHORITY.contact_details.line_three,
    address_line_4=TEST_AUTHORITY.contact_details.city,
    postcode=TEST_AUTHORITY.contact_details.post_code,
    notification_email_address="notify@email.com",
    default_privacy_notice_url="test-privacy-notice-url",
)

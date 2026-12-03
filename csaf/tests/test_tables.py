from utilities.testing import TestCase
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from csaf.tables import render_acceptance_status_dropdown
from csaf import models


class RenderAcceptanceStatusDropdownTestCase(TestCase):
    """tests the helper function render_acceptance_status_dropdown."""

    @classmethod
    def setUpTestData(cls):
        """setup csaf_match"""
        cls.csaf_document = models.CsafDocument.objects.create(
            title="Test1",
            docurl="https://example.com/.well-known/csaf/provider-metadata.json"
        )
        cls.csaf_match = models.CsafMatch.objects.create(
            csaf_document=cls.csaf_document,
            score=0.9,
            acceptance_status=models.CsafMatch.AcceptanceStatus.CONFIRMED
        )


    def test_exclude_new(self):
        """tests the exclude new parameter"""
        self.add_permissions('csaf.edit_csafmatch')
        user = get_user_model().objects.get(username="testuser")
        request = RequestFactory().get('/')
        request.user = user
        record = self.csaf_match

        result = render_acceptance_status_dropdown(record, request, exclude_new=False)
        self.assertIn("New", result)
        self.assertIn("Reopened", result)
        result = render_acceptance_status_dropdown(record, request, exclude_new=True)
        self.assertNotIn("New", result)
        self.assertIn("Reopened", result)

from core.models import ObjectType
from dcim.models import Device, DeviceRole, DeviceType, Manufacturer, ModuleType, Site
from django.urls import reverse
from django.contrib.messages import ERROR, get_messages
from extras.choices import CustomFieldTypeChoices
from extras.models import CustomField
from utilities.testing import TestCase

from d3c.models import Software
from csaf import models
from csaf.tables import encode_acceptance_status
from csaf.views import has_custom_field


class HasCustomFieldTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        manufacturer = Manufacturer.objects.create(name='Manufacturer', slug='manufacturer')
        cls.device_type = DeviceType.objects.create(manufacturer=manufacturer, model='Device Type', slug='device-type')

        device_type_field = CustomField.objects.create(name='csaf_test_device_type_field', type=CustomFieldTypeChoices.TYPE_TEXT)
        device_type_field.object_types.set([ObjectType.objects.get_for_model(DeviceType)])
        module_type_field = CustomField.objects.create(name='csaf_test_module_type_field', type=CustomFieldTypeChoices.TYPE_TEXT)
        module_type_field.object_types.set([ObjectType.objects.get_for_model(ModuleType)])

    def test_assigned_field(self):
        self.assertTrue(has_custom_field(self.device_type, 'csaf_test_device_type_field'))

    def test_field_of_other_model(self):
        self.assertFalse(has_custom_field(self.device_type, 'csaf_test_module_type_field'))

    def test_unknown_field(self):
        self.assertFalse(has_custom_field(self.device_type, 'csaf_test_unknown_field'))

    def test_no_object(self):
        self.assertFalse(has_custom_field(None, 'csaf_test_device_type_field'))


class CsafMatchListViewTestCase(TestCase):
    """Check CsafMatchListView and some information about bulk actions."""

    @classmethod
    def setUpTestData(cls):
        cls.csaf_document = models.CsafDocument.objects.create(
            title="Test1",
            docurl="https://example.com/.well-known/csaf/provider-metadata.json"
        )
        cls.csaf_match = models.CsafMatch.objects.create(
            csaf_document=cls.csaf_document, score=0.9
        )

    def test_for_hidden_pk_or_pk2_inputs(self):
        """Get the csaf match list view and check for hidden pk/pk2 inputs."""
        self.add_permissions(
            'csaf.view_csafmatch',
            'csaf.change_csafmatch',
            'csaf.edit_csafmatch')
        response = self.client.get(reverse('plugins:csaf:csafmatch_list'))
        self.assertHttpStatus(response, 200)
        self.assertNotContains(response, 'input type="hidden" name="pk2"')
        self.assertNotContains(response, 'input type="hidden" name="pk"')

    def test_set_acceptance_status(self):
        """Get the csaf match list view and check for hidden pk/pk2 inputs."""
        self.add_permissions(
            'csaf.view_csafmatch',
            'csaf.change_csafmatch',
            'csaf.edit_csafmatch')
        payload = {
            "statusString": "1101",
            "return_url": "/plugins/csaf/csafmatch/?statusString=1101",
            "targetAccStatus": encode_acceptance_status("O", self.csaf_match.pk)
        }
        response = self.client.post(
            reverse('plugins:csaf:csafmatch_list'),
            payload
        )
        self.assertHttpStatus(response, 302)
        self.assertEqual(
            models.CsafMatch.objects.get(
                pk=self.csaf_match.pk
            ).acceptance_status,
            models.CsafMatch.AcceptanceStatus.REOPENED
        )

    def test_acceptance_status_without_new(self):
        """Get the csaf match confirmed view and check for new accecptance status"""
        self.add_permissions(
            'csaf.view_csafmatch',
            'csaf.change_csafmatch',
            'csaf.edit_csafmatch')
        self.csaf_match.acceptance_status = models.CsafMatch.AcceptanceStatus.CONFIRMED
        self.csaf_match.save()
        response = self.client.get(reverse('plugins:csaf:csafmatch_confirmed'))
        self.assertContains(response, 'Confirmed')
        self.assertContains(response, 'Reopened')
        self.assertNotContains(response, 'New')

    def test_device_csaf_match_without_new_acceptance_status(self):
        """Get the device csaf match and check for the status"""
        self.add_permissions(
            'csaf.view_csafmatch',
            'csaf.change_csafmatch',
            'csaf.edit_csafmatch',
            'dcim.view_device',
            'dcim.change_device'
        )
        manufacturer = Manufacturer.objects.create(name='Manufacturer', slug='manufacturer')
        device = Device.objects.create(
            name='Device',
            device_type=DeviceType.objects.create(manufacturer=manufacturer, model='Device Type', slug='device-type'),
            role=DeviceRole.objects.create(name='Role', slug='role'),
            site=Site.objects.create(name='Site', slug='site'),
        )
        self.csaf_match.acceptance_status = models.CsafMatch.AcceptanceStatus.CONFIRMED
        self.csaf_match.device = device
        self.csaf_match.save()
        response = self.client.get(
            reverse('dcim:device_csafmatchlistfordeviceview', kwargs={'pk': device.pk})
        )
        self.assertContains(response, 'Confirmed')
        self.assertContains(response, 'Reopened')
        self.assertNotContains(response, 'New')


    def test_software_csaf_match_without_new(self):
        """Get the software csaf match and check for the acceptance status"""
        self.add_permissions(
            'csaf.view_csafmatch',
            'csaf.change_csafmatch',
            'csaf.edit_csafmatch',
            'd3c.view_software',
            'd3c.change_software'
        )
        manufacturer = Manufacturer.objects.create(name='Manufacturer', slug='manufacturer')
        software = Software.objects.create(name='Software', manufacturer= manufacturer)
        self.csaf_match.acceptance_status = models.CsafMatch.AcceptanceStatus.CONFIRMED
        self.csaf_match.software = software
        self.csaf_match.save()
        response = self.client.get(
            reverse('plugins:d3c:software_matchlistforsoftware', kwargs={'pk': software.pk})
        )
        self.assertContains(response, 'Confirmed')
        self.assertContains(response, 'Reopened')
        self.assertNotContains(response, 'New')

    def test_csaf_match_try_to_set_forbidden_new(self):
        """Try to set forbidden new acceptance status in the
        confirmed csaf match list view."""
        self.add_permissions(
            'csaf.view_csafmatch',
            'csaf.change_csafmatch',
            'csaf.edit_csafmatch',
            'd3c.view_software',
            'd3c.change_software'
        )
        manufacturer = Manufacturer.objects.create(name='Manufacturer', slug='manufacturer')
        software = Software.objects.create(name='Software', manufacturer=manufacturer)
        self.csaf_match.acceptance_status = models.CsafMatch.AcceptanceStatus.CONFIRMED
        self.csaf_match.software = software
        self.csaf_match.save()
        payload = {
            "statusString": "1101",
            "return_url": "/plugins/csaf/csafmatch/?statusString=1101",
            "targetAccStatus": encode_acceptance_status("N", self.csaf_match.pk)
        }
        response = self.client.post(
            reverse('plugins:csaf:csafmatch_confirmed'),
            payload
        )
        self.assertHttpStatus(response, 200)
        errors = [
            str(m)
            for m in get_messages(response.wsgi_request)
            if m.level == ERROR
        ]
        self.assertEqual(
            errors[0],
            "CSAF-Match AcceptanceStatus New not allowed"
        )

    def test_software_csaf_match_try_to_set_new(self):
        """Try to set forbidden new acceptance status in the software csaf
        match view."""
        self.add_permissions(
            'csaf.view_csafmatch',
            'csaf.change_csafmatch',
            'csaf.edit_csafmatch',
            'd3c.view_software',
            'd3c.change_software'
        )
        manufacturer = Manufacturer.objects.create(
            name='Manufacturer', slug='manufacturer'
        )
        software = Software.objects.create(
            name='Software', manufacturer=manufacturer
        )
        self.csaf_match.acceptance_status = models.CsafMatch.AcceptanceStatus.CONFIRMED
        self.csaf_match.software = software
        self.csaf_match.save()
        payload = {
            "statusString": "1101",
            "return_url": "/plugins/csaf/csafmatch/?statusString=1101",
            "targetAccStatus": encode_acceptance_status("N", self.csaf_match.pk)
        }
        response = self.client.post(
            reverse('plugins:d3c:software_matchlistforsoftware', kwargs={'pk': software.pk}),
            payload
        )
        self.assertHttpStatus(response, 302)
        errors = [
            str(m)
            for m in get_messages(response.wsgi_request)
            if m.level == ERROR
        ]
        self.assertEqual(
            errors[0],
            "CSAF-Match AcceptanceStatus New not allowed"
        )

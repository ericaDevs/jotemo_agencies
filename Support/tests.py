from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Inquiry


class InquiryApiTests(TestCase):
    def test_admin_session_cookie_can_fetch_inquiries(self):
        admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.test',
            password='test-password',
        )
        self.client.force_login(admin)
        self.client.cookies['admin_sessionid'] = self.client.cookies['sessionid'].value
        del self.client.cookies['sessionid']
        Inquiry.objects.create(full_name='Test Client', message='Please call back')

        response = self.client.get(reverse('inquiries_api'))
        data = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['inquiries'][0]['full_name'], 'Test Client')
        self.assertEqual(data['metrics']['total'], 1)

    def test_inquiry_api_rejects_anonymous_requests(self):
        response = self.client.get(reverse('inquiries_api'))

        self.assertEqual(response.status_code, 403)

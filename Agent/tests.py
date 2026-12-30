from django.test import TestCase
from django.contrib.auth.models import User


class LoginViewTests(TestCase):
    def test_authenticated_admin_can_open_login_form(self):
        admin = User.objects.create_user(
            username='admin',
            password='password',
            is_staff=True,
        )
        self.client.force_login(admin)

        response = self.client.get('/login', follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'auth/login.html')
        self.assertTrue(response.wsgi_request.user.is_authenticated)

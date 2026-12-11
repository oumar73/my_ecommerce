from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class LogoutViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='logout-user',
            password='test-password',
        )
        self.client.force_login(self.user)

    def test_get_does_not_log_out_user(self):
        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)

    def test_post_logs_out_user_and_redirects_home(self):
        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('catalog:home'))
        self.assertNotIn('_auth_user_id', self.client.session)

from django.conf import settings
from django.test import SimpleTestCase


class ProxySettingsTest(SimpleTestCase):
    def test_forwarded_host_is_disabled_by_default(self):
        self.assertFalse(settings.USE_X_FORWARDED_HOST)
        self.assertFalse(settings.USE_X_FORWARDED_PORT)

    def test_default_proxy_count_does_not_trust_client_headers(self):
        self.assertEqual(settings.REST_FRAMEWORK["NUM_PROXIES"], 0)

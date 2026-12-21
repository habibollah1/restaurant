from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase


class StaticSettingsTest(SimpleTestCase):
    def test_static_root_is_configured(self):
        self.assertTrue(settings.STATIC_URL)
        self.assertEqual(Path(settings.STATIC_ROOT).name, "staticfiles")

    def test_media_root_is_separate_from_static_root(self):
        self.assertTrue(settings.MEDIA_URL)
        self.assertEqual(Path(settings.MEDIA_ROOT).name, "media")
        self.assertNotEqual(Path(settings.STATIC_ROOT), Path(settings.MEDIA_ROOT))

    def test_whitenoise_middleware_is_enabled(self):
        self.assertIn(
            "whitenoise.middleware.WhiteNoiseMiddleware",
            settings.MIDDLEWARE,
        )

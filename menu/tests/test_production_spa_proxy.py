from pathlib import Path

from django.test import SimpleTestCase


BASE_DIR = Path(__file__).resolve().parents[2]


class ProductionSpaProxyTests(SimpleTestCase):
    def test_nginx_serves_spa_and_proxies_api_prefixes(self):
        locations = (BASE_DIR / "nginx" / "location_app.conf").read_text(
            encoding="utf-8"
        )
        self.assertIn("root /var/www/frontend;", locations)
        self.assertIn("try_files $uri $uri/ /index.html;", locations)
        self.assertIn("location @spa", locations)
        self.assertIn("location ^~ /payments/", locations)
        self.assertIn("location ^~ /auth/", locations)
        self.assertIn("location ^~ /foods/", locations)
        self.assertIn("location ^~ /orders/", locations)
        self.assertIn('if ($http_accept ~* text/html)', locations)

    def test_production_compose_builds_frontend_before_nginx(self):
        compose = (BASE_DIR / "docker-compose.prod.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("frontend:", compose)
        self.assertIn("frontend_dist:/var/www/frontend:ro", compose)
        self.assertIn("service_completed_successfully", compose)
        self.assertIn("context: ./frontend", compose)

    def test_frontend_dockerfile_builds_dist(self):
        dockerfile = (BASE_DIR / "frontend" / "Dockerfile").read_text(
            encoding="utf-8"
        )
        self.assertIn("npm run build", dockerfile)
        self.assertIn("/frontend_dist/", dockerfile)

from pathlib import Path

from django.test import SimpleTestCase


BASE_DIR = Path(__file__).resolve().parents[2]


class EntrypointMigrationTests(SimpleTestCase):
    def test_entrypoint_runs_migrate_before_collectstatic(self):
        entrypoint = (BASE_DIR / "docker" / "entrypoint.sh").read_text(
            encoding="utf-8"
        )
        self.assertIn('RUN_MIGRATIONS:-1', entrypoint)
        self.assertIn("python manage.py migrate --noinput", entrypoint)
        self.assertIn("python manage.py collectstatic --noinput", entrypoint)
        self.assertLess(
            entrypoint.index("migrate --noinput"),
            entrypoint.index("collectstatic --noinput"),
        )

    def test_production_compose_runs_migrate_on_web_only(self):
        compose = (BASE_DIR / "docker-compose.prod.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn('RUN_MIGRATIONS: "1"', compose)
        self.assertIn('RUN_MIGRATIONS: "0"', compose)
        web_block = compose.split("\n  db:", 1)[0]
        expire_block = compose.split("\n  expire-orders:", 1)[1].split(
            "\n  nginx:", 1
        )[0]
        self.assertIn('RUN_MIGRATIONS: "1"', web_block)
        self.assertIn('RUN_MIGRATIONS: "0"', expire_block)

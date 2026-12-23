import os
import runpy
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from ujmikamiapp import settings as project_settings


class ProductionSettingsTests(SimpleTestCase):
    def test_https_behind_azure_ingress(self):
        env = {
            "PRODUCTION": "true",
            "DEBUG": "true",
            "DATABASE_URL": "sqlite://:memory:",
            "AZURE_ACCOUNT_NAME": "teststorage",
            "AZURE_ACCOUNT_KEY": "test-key",
        }
        with patch.dict(os.environ, env):
            config = runpy.run_path(project_settings.__file__)
        self.assertFalse(config["DEBUG"])
        self.assertTrue(config["SESSION_COOKIE_SECURE"])
        self.assertTrue(config["CSRF_COOKIE_SECURE"])
        https = {key: value for key, value in config.items() if key.startswith("SECURE_")}
        with self.settings(**https):
            response = self.client.get("/admin/login/")
            self.assertRedirects(response, "https://testserver/admin/login/", 301, fetch_redirect_response=False)
            response = self.client.get("/admin/login/", HTTP_X_FORWARDED_PROTO="https")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["Strict-Transport-Security"], "max-age=3600")

    @override_settings(CORS_ALLOWED_ORIGINS=["https://portfolio.example"])
    def test_cors_is_limited_to_public_reads(self):
        origin = "https://portfolio.example"
        response = self.client.options("/api/projects/", HTTP_ORIGIN=origin, HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET")
        self.assertEqual(response.headers["Access-Control-Allow-Origin"], origin)
        self.assertEqual(response.headers["Access-Control-Allow-Methods"], "GET, HEAD, OPTIONS")
        response = self.client.get("/admin/login/", HTTP_ORIGIN=origin)
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)

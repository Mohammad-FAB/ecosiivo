import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "cache", Path(__file__).parents[1] / "ops/configure-nginx-cache.py"
)
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)

SAMPLE = """server {
    listen 80;
    server_name ecosiivo.fi;
    return 301 https://ecosiivo.fi$request_uri;
}
server {
    listen 443 ssl;
    server_name ecosiivo.fi;
    root /var/www/ecosiivo-deploy/current;
    index index.html;
    add_header X-Content-Type-Options nosniff;
    location / {
        try_files $uri $uri/ =404;
    }
}
"""


class CacheTests(unittest.TestCase):
    def test_patch_preserves_existing_config_and_is_idempotent(self):
        patched = cache.proposed_config(SAMPLE)
        block = "\n" + "\n".join("    " + item for item in cache.DIRECTIVES)
        self.assertEqual(patched.replace(block, ""), SAMPLE)
        self.assertEqual(cache.proposed_config(patched), patched)

    def test_unexpected_root_stops(self):
        with self.assertRaises(ValueError):
            cache.proposed_config(SAMPLE.replace(cache.ROOT, "/var/www/html"))
        with self.assertRaises(ValueError):
            cache.proposed_config(SAMPLE.replace("index index.html;", "root /var/www/other;"))

    def test_existing_cache_setting_stops(self):
        for directive in ("expires 1d;", "etag off;", "open_file_cache max=500;",
                          'add_header "Cache-Control" "max-age=3600";'):
            with self.subTest(directive=directive), self.assertRaises(ValueError):
                cache.proposed_config(SAMPLE.replace("index index.html;", directive))

    def test_verify_accepts_200_and_304(self):
        headers = {"etag": ['"123"'], "last-modified": ["date"], "cache-control": ["no-cache"]}
        with patch.object(cache, "response", side_effect=[(200, headers), (304, headers)] * len(cache.PATHS)):
            cache.verify_policy()

    def test_verify_rejects_stale_policy(self):
        headers = {"etag": ['"123"'], "last-modified": ["date"], "cache-control": ["max-age=300"]}
        with patch.object(cache, "response", side_effect=[(200, headers), (304, headers)]):
            with self.assertRaises(RuntimeError):
                cache.verify_policy()

    def test_verify_rejects_missing_304(self):
        headers = {"etag": ['"123"'], "last-modified": ["date"], "cache-control": ["no-cache"]}
        with patch.object(cache, "response", side_effect=[(200, headers), (200, headers)]):
            with self.assertRaises(RuntimeError):
                cache.verify_policy()


    def test_reload_waits_for_new_worker(self):
        with patch.object(cache, "verify_policy", side_effect=[RuntimeError("old worker"), None]) as verify, \
                patch.object(cache.time, "sleep") as sleep:
            cache.verify_after_reload(attempts=3, delay=2)
            self.assertEqual(verify.call_count, 2)
            sleep.assert_called_once_with(2)

    def test_reload_keeps_rollback_on_persistent_failure(self):
        with patch.object(cache, "verify_policy", side_effect=RuntimeError("wrong header")) as verify, \
                patch.object(cache.time, "sleep") as sleep:
            with self.assertRaisesRegex(RuntimeError, "wrong header"):
                cache.verify_after_reload(attempts=3, delay=2)
            self.assertEqual(verify.call_count, 3)
            self.assertEqual(sleep.call_count, 2)


if __name__ == "__main__":
    unittest.main()

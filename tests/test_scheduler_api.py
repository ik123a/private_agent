import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.api.main import app
from backend.core.scheduler import CronScheduler


class SchedulerAPITests(unittest.TestCase):
    def test_local_only_configuration_disable_and_archive_keep_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            scheduler=CronScheduler(legacy_path=Path(tmp)/'schedules.json')
            with patch('backend.api.main.cron_scheduler',scheduler):
                client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000))
                self.assertEqual(client.get('/api/schedules').status_code,401)
                client.post('/api/session',headers={'authorization':'Bearer integration-test-token'})
                bad=client.post('/api/schedules',json={'name':'Bad','prompt':'Cloud','model_id':'nvidia/test'})
                self.assertEqual(bad.status_code,400)
                response=client.post('/api/schedules',json={'name':'Local','prompt':'Inspect','interval_seconds':10})
                self.assertEqual(response.status_code,200)
                identity=response.json()['job']['id']
                self.assertEqual(client.post(f'/api/schedules/{identity}/enabled',json={'enabled':False}).status_code,200)
                self.assertEqual(client.post(f'/api/schedules/{identity}/enabled',json={'enabled':True},
                    headers={'origin':'https://evil.example'}).status_code,403)
                self.assertEqual(client.delete(f'/api/schedules/{identity}').status_code,200)
                job=client.get('/api/schedules').json()['schedules'][0]
                self.assertTrue(job['archived'])
                self.assertFalse(job['enabled'])
                self.assertEqual(client.post(f'/api/schedules/{identity}/enabled',json={'enabled':True}).status_code,409)

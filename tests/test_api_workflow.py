import unittest

from backend.app import create_app


class TestAPIWorkflow(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_full_custom_workflow(self):
        data_response = self.client.post(
            '/api/data/generate',
            json={'num_bins': 40, 'num_vehicles': 10, 'num_workers': 20}
        )
        self.assertEqual(data_response.status_code, 200)
        data_payload = data_response.get_json()
        self.assertEqual(data_payload['status'], 'success')

        bins = data_payload['bins']
        vehicles = data_payload['vehicles']
        workers = data_payload['workers']

        zone_response = self.client.post('/api/zones/analyze', json={'bins': bins})
        self.assertEqual(zone_response.status_code, 200)
        zone_payload = zone_response.get_json()
        self.assertEqual(zone_payload['status'], 'success')
        self.assertIn('prioritized_bins', zone_payload)

        optimize_response = self.client.post(
            '/api/routes/optimize',
            json={'bins': bins, 'vehicles': vehicles, 'workers': workers}
        )
        self.assertEqual(optimize_response.status_code, 200)
        optimize_payload = optimize_response.get_json()
        self.assertEqual(optimize_payload['status'], 'success')
        self.assertIn('routes', optimize_payload)
        self.assertIn('selected_vehicles', optimize_payload)
        self.assertIn('assignments', optimize_payload)
        self.assertIn('map_data', optimize_payload)

        analytics_response = self.client.post(
            '/api/analytics/performance',
            json={
                'routes': optimize_payload.get('routes', []),
                'vehicles': vehicles,
                'workers': workers
            }
        )
        self.assertEqual(analytics_response.status_code, 200)
        analytics_payload = analytics_response.get_json()
        self.assertEqual(analytics_payload['status'], 'success')
        self.assertIn('metrics', analytics_payload)

    def test_ghmc_data_generation_endpoint(self):
        ghmc_response = self.client.get('/api/data/generate-ghmc')
        self.assertEqual(ghmc_response.status_code, 200)
        ghmc_payload = ghmc_response.get_json()

        self.assertEqual(ghmc_payload['status'], 'success')
        self.assertIn(ghmc_payload['data_source'], ['ghmc_public_dataset', 'ghmc_simulated_fallback'])
        self.assertGreater(len(ghmc_payload.get('bins', [])), 0)
        self.assertGreater(len(ghmc_payload.get('vehicles', [])), 0)
        self.assertGreater(len(ghmc_payload.get('workers', [])), 0)
        self.assertIn('fleet_metrics', ghmc_payload)

    def test_full_workflow_endpoint(self):
        workflow_response = self.client.post(
            '/api/workflow/run',
            json={'use_ghmc_data': False, 'num_bins': 30, 'num_vehicles': 8, 'num_workers': 12}
        )
        self.assertEqual(workflow_response.status_code, 200)

        workflow_payload = workflow_response.get_json()
        self.assertEqual(workflow_payload['status'], 'success')
        self.assertIn('zones', workflow_payload)
        self.assertIn('prioritized_bins', workflow_payload)
        self.assertIn('selected_vehicles', workflow_payload)
        self.assertIn('assignments', workflow_payload)
        self.assertIn('routes', workflow_payload)
        self.assertIn('map_data', workflow_payload)
        self.assertIn('metrics', workflow_payload)


if __name__ == '__main__':
    unittest.main()

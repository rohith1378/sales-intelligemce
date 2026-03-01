import unittest
import json
import os
import sqlite3
import pandas as pd
from app import app
import analytics

class TestSalesInput(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        # Backup DB if needed, but for now we'll just add data and check
        
    def test_1_add_sales_record_direct(self):
        print("\nTesting direct DB insertion...")
        initial_df = analytics.load_sales_data()
        initial_count = len(initial_df)
        
        success = analytics.add_sales_record(
            order_date='2025-01-01',
            country='TestCountry',
            state='TestState',
            product_category='TestCategory',
            sales_amount=5000
        )
        self.assertTrue(success)
        
        new_df = analytics.load_sales_data()
        self.assertEqual(len(new_df), initial_count + 1)
        print("Direct insertion successful.")

    def test_2_api_add_sales(self):
        print("\nTesting API /api/add_sales...")
        payload = {
            'order_date': '2025-02-01',
            'country': 'USA',
            'state': 'California',
            'product_category': 'API_Test',
            'sales_amount': 10000
        }
        
        response = self.app.post('/api/add_sales', 
                                 data=json.dumps(payload),
                                 content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Sales record added successfully')
        print("API insertion successful.")

    def test_3_forecast_update(self):
        print("\nVerifying forecast update...")
        # Get forecast
        response = self.app.get('/api/forecast')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        
        # Check if we have data
        self.assertTrue(len(data) > 0)
        print("Forecast API returned data.")
        
        # Check structure
        first_item = data[0]
        self.assertIn('Expected Revenue', first_item)
        self.assertIn('Lower Bound', first_item)
        self.assertIn('Upper Bound', first_item)
        print(f"Forecast keys verified. Sample: {first_item}")

if __name__ == '__main__':
    unittest.main()

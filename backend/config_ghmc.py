"""
GHMC Database Configuration
Stores API endpoints, authentication, and database connection details
"""
import os
from dotenv import load_dotenv

load_dotenv()

class GHMCConfig:
    """GHMC specific configuration"""
    
    # API Configuration
    GHMC_API_BASE_URL = os.getenv(
        'GHMC_API_BASE_URL',
        'https://ghmc-api.hyderabad.gov.in/api/v1'
    )
    GHMC_API_KEY = os.getenv('GHMC_API_KEY', '')
    GHMC_API_SECRET = os.getenv('GHMC_API_SECRET', '')
    
    # Database Configuration (if direct DB access is available)
    GHMC_DB_HOST = os.getenv('GHMC_DB_HOST', 'localhost')
    GHMC_DB_PORT = int(os.getenv('GHMC_DB_PORT', 5432))
    GHMC_DB_NAME = os.getenv('GHMC_DB_NAME', 'ghmc_waste_management')
    GHMC_DB_USER = os.getenv('GHMC_DB_USER', '')
    GHMC_DB_PASSWORD = os.getenv('GHMC_DB_PASSWORD', '')
    
    # Data sync configuration
    SYNC_INTERVAL_HOURS = int(os.getenv('GHMC_SYNC_INTERVAL_HOURS', 6))
    CACHE_DURATION_MINUTES = int(os.getenv('GHMC_CACHE_DURATION_MINUTES', 60))
    
    # Endpoints
    ENDPOINTS = {
        'bins': '/bins',
        'bins_by_zone': '/bins/zone/{zone_id}',
        'bins_high_fill': '/bins/high-fill-level',
        'collection_schedule': '/collection-schedule',
        'zone_stats': '/zones/stats',
        'vehicles': '/vehicles',
        'workers': '/workers',
        'collection_logs': '/collection-logs'
    }
    
    # Zone mapping (Hyderabad GHMC Zones)
    ZONE_MAPPING = {
        'zone_1': 'Charminar',
        'zone_2': 'Khairatabad',
        'zone_3': 'Kukatpally',
        'zone_4': 'Serilingampally',
        'zone_5': 'LB Nagar',
        'zone_6': 'Secunderabad'
    }
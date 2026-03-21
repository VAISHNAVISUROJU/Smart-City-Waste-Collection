import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration"""
    DEBUG = False
    TESTING = False
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    GOOGLE_MAPS_API_KEY = os.getenv('GOOGLE_MAPS_API_KEY', '')
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///waste_system.db')
    
    # Optimization parameters
    FILL_LEVEL_THRESHOLD = 0.8
    MIN_CLUSTER_SIZE = 2
    MAX_CLUSTER_SIZE = 10
    NUM_CLUSTERS = 5
    
    # Zone configuration
    CITY_CENTER_LAT = 40.7128
    CITY_CENTER_LNG = -74.0060
    ZONE_RADIUS_KM = 5
    NUM_ZONES = 6
    
    # Vehicle constraints
    FUEL_EFFICIENCY_THRESHOLD = 5.0
    MAX_POLLUTION_LEVEL = 150
    
    # Worker constraints
    MIN_AGE_FOR_HEAVY_WORK = 25
    MAX_AGE_FOR_HEAVY_WORK = 60

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False

class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    DATABASE_URL = 'sqlite:///:memory:'

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False

config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

def get_config():
    """Get configuration based on environment"""
    env = os.getenv('FLASK_ENV', 'development')
    return config.get(env, config['default'])
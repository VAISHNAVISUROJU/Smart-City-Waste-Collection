"""
Updated Flask app with GHMC integration
"""
import sys
import os
from flask import Flask, render_template, jsonify, request
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import get_config
from backend.config_ghmc import GHMCConfig
from backend.clients.ghmc_client import GHMCAPIClient
from backend.modules.ghmc_cache_manager import GHMCCacheManager
from backend.services.ghmc_sync_service import GHMCSyncService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app(config=None):
    """Application factory with GHMC integration"""
    app = Flask(__name__, template_folder='../frontend', static_folder='../frontend')
    
    if config is None:
        config = get_config()
    
    app.config.from_object(config)
    
    # Initialize GHMC components
    ghmc_config = GHMCConfig()
    ghmc_client = GHMCAPIClient(ghmc_config)
    cache_manager = GHMCCacheManager(
        cache_dir='cache',
        cache_duration_minutes=ghmc_config.CACHE_DURATION_MINUTES
    )
    sync_service = GHMCSyncService(
        ghmc_client=ghmc_client,
        cache_manager=cache_manager,
        config=ghmc_config
    )
    
    # Start automatic sync
    sync_service.start_scheduler(ghmc_config.SYNC_INTERVAL_HOURS)
    
    logger.info("✅ GHMC integration initialized")
    
    # Register blueprints
    from backend.api.v1 import ghmc_routes
    ghmc_routes.ghmc_client = ghmc_client
    ghmc_routes.cache_manager = cache_manager
    ghmc_routes.sync_service = sync_service
    app.register_blueprint(ghmc_routes.ghmc_bp)
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({
            'status': 'healthy',
            'message': 'Smart City System with GHMC Integration is running',
            'ghmc_status': sync_service.get_sync_status()
        })
    
    return app

if __name__ == '__main__':
    app = create_app()
    logger.info("Starting Flask application with GHMC Database Integration")
    app.run(debug=True, port=5000, host='0.0.0.0')
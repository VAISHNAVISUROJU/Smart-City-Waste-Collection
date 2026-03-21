from flask_socketio import SocketIO, emit, join_room, leave_room
import json
from datetime import datetime

class WebSocketServer:
    """Real-time WebSocket server for live tracking"""
    
    def __init__(self, app):
        self.socketio = SocketIO(app, cors_allowed_origins="*")
        self.active_connections = {}
        self.setup_handlers()
    
    def setup_handlers(self):
        """Setup WebSocket event handlers"""
        
        @self.socketio.on('connect')
        def handle_connect():
            user_id = 'user_' + datetime.now().isoformat()
            self.active_connections[user_id] = {
                'sid': user_id,
                'connected_at': datetime.now().isoformat()
            }
            emit('connection_response', {'status': 'connected', 'user_id': user_id})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            emit('connection_response', {'status': 'disconnected'})
        
        @self.socketio.on('subscribe_vehicle_location')
        def handle_vehicle_subscription(data):
            vehicle_id = data.get('vehicle_id')
            join_room(f'vehicle_{vehicle_id}')
            emit('subscription_response', {
                'status': 'subscribed',
                'vehicle_id': vehicle_id
            })
        
        @self.socketio.on('subscribe_route_updates')
        def handle_route_subscription(data):
            route_id = data.get('route_id')
            join_room(f'route_{route_id}')
            emit('subscription_response', {
                'status': 'subscribed',
                'route_id': route_id
            })
    
    def broadcast_vehicle_location(self, vehicle_id, location):
        """Broadcast vehicle location update"""
        self.socketio.emit('vehicle_location_update', {
            'vehicle_id': vehicle_id,
            'location': location,
            'timestamp': datetime.now().isoformat()
        }, room=f'vehicle_{vehicle_id}')
    
    def broadcast_route_update(self, route_id, update_data):
        """Broadcast route update"""
        self.socketio.emit('route_update', {
            'route_id': route_id,
            'data': update_data,
            'timestamp': datetime.now().isoformat()
        }, room=f'route_{route_id}')
    
    def broadcast_notification(self, user_id, notification):
        """Broadcast notification to user"""
        self.socketio.emit('notification', {
            'message': notification,
            'timestamp': datetime.now().isoformat()
        }, room=user_id)
    
    def get_active_connections(self):
        """Get list of active connections"""
        return self.active_connections
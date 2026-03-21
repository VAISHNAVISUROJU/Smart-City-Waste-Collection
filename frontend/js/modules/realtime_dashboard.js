class RealtimeDashboard {
    constructor(config) {
        this.config = config;
        this.socket = null;
        this.vehicleLocations = {};
        this.routeUpdates = {};
        this.metrics = {
            totalDistance: 0,
            fuelConsumed: 0,
            emissions: 0,
            workload: 0
        };
    }
    
    connect() {
        this.socket = io(this.config.serverUrl);
        
        this.socket.on('connect', () => {
            console.log('Connected to real-time server');
            this.updateDashboardStatus('online');
        });
        
        this.socket.on('vehicle_location_update', (data) => {
            this.handleVehicleUpdate(data);
        });
        
        this.socket.on('route_update', (data) => {
            this.handleRouteUpdate(data);
        });
        
        this.socket.on('notification', (data) => {
            this.handleNotification(data);
        });
        
        this.socket.on('disconnect', () => {
            this.updateDashboardStatus('offline');
        });
    }
    
    subscribeToVehicle(vehicleId) {
        if (this.socket) {
            this.socket.emit('subscribe_vehicle_location', {
                vehicle_id: vehicleId
            });
        }
    }
    
    subscribeToRoute(routeId) {
        if (this.socket) {
            this.socket.emit('subscribe_route_updates', {
                route_id: routeId
            });
        }
    }
    
    handleVehicleUpdate(data) {
        this.vehicleLocations[data.vehicle_id] = {
            location: data.location,
            timestamp: new Date(data.timestamp)
        };
        this.updateMapMarker(data.vehicle_id, data.location);
        this.updateVehiclePanel(data.vehicle_id, data.location);
    }
    
    handleRouteUpdate(data) {
        this.routeUpdates[data.route_id] = data.data;
        this.updateRouteDisplay(data.route_id, data.data);
        this.updateMetrics(data.data);
    }
    
    handleNotification(data) {
        this.showNotificationAlert(data.message, data.timestamp);
    }
    
    updateDashboardStatus(status) {
        const statusElement = document.getElementById('dashboard-status');
        if (statusElement) {
            statusElement.textContent = status.toUpperCase();
            statusElement.className = status === 'online' ? 'status-online' : 'status-offline';
        }
    }
    
    updateMapMarker(vehicleId, location) {
        // Update vehicle marker on Google Map
        const marker = this.getMarker(vehicleId);
        if (marker) {
            marker.setPosition({
                lat: location.lat,
                lng: location.lng
            });
        }
    }
    
    updateMetrics(routeData) {
        this.metrics.totalDistance += routeData.distance || 0;
        this.metrics.fuelConsumed += routeData.fuel || 0;
        this.metrics.emissions += routeData.emissions || 0;
        
        document.getElementById('metric-distance').textContent = 
            this.metrics.totalDistance.toFixed(2) + ' km';
        document.getElementById('metric-fuel').textContent = 
            this.metrics.fuelConsumed.toFixed(2) + ' L';
        document.getElementById('metric-emissions').textContent = 
            this.metrics.emissions.toFixed(2) + ' kg CO2';
    }
    
    showNotificationAlert(message, timestamp) {
        const notificationPanel = document.getElementById('notifications-panel');
        if (notificationPanel) {
            const notification = document.createElement('div');
            notification.className = 'notification-item';
            notification.innerHTML = `
                <p>${message}</p>
                <small>${new Date(timestamp).toLocaleTimeString()}</small>
            `;
            notificationPanel.insertBefore(notification, notificationPanel.firstChild);
            
            if (notificationPanel.children.length > 10) {
                notificationPanel.removeChild(notificationPanel.lastChild);
            }
        }
    }
}

// Initialize
const defaultServerUrl =
    (typeof window !== 'undefined' &&
        window.REALTIME_DASHBOARD_SERVER_URL &&
        typeof window.REALTIME_DASHBOARD_SERVER_URL === 'string' &&
        window.REALTIME_DASHBOARD_SERVER_URL.trim() !== '')
        ? window.REALTIME_DASHBOARD_SERVER_URL
        : 'http://localhost:5000';

const dashboard = new RealtimeDashboard({
    serverUrl: defaultServerUrl
});
dashboard.connect();
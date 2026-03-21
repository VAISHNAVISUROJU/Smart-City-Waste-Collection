import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
import pickle

class FillLevelPredictor:
    """Predict bin fill level using ARIMA"""
    
    def __init__(self):
        try:
            from statsmodels.tsa.arima.model import ARIMA
            self.ARIMA = ARIMA
        except ImportError:
            print("statsmodels not installed")
    
    def predict_fill_level(self, historical_data, steps=7):
        """Predict future fill levels"""
        model = self.ARIMA(historical_data, order=(1,1,1))
        results = model.fit()
        forecast = results.get_forecast(steps=steps)
        return forecast.predicted_mean

class VehicleHealthPredictor:
    """Predict vehicle failure using Random Forest"""
    
    def __init__(self):
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
        self.trained = False
    
    def train(self, X, y):
        """Train vehicle health predictor"""
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, y)
        self.trained = True
    
    def predict_health(self, vehicle_features):
        """Predict vehicle health score"""
        if not self.trained:
            return None
        
        X_scaled = self.scaler.transform([vehicle_features])
        return self.model.predict(X_scaled)[0]
    
    def get_failure_probability(self, vehicle_features):
        """Get probability of vehicle failure"""
        health_score = self.predict_health(vehicle_features)
        return max(0, 1 - (health_score / 100))

class RouteOptimalityPredictor:
    """Predict optimal route using Neural Network"""
    
    def __init__(self, input_size):
        self.model = MLPRegressor(
            hidden_layer_sizes=(128, 64, 32),
            max_iter=1000,
            random_state=42
        )
        self.scaler = StandardScaler()
        self.trained = False
    
    def train(self, X, y):
        """Train route predictor"""
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, y)
        self.trained = True
    
    def predict_optimal_distance(self, route_features):
        """Predict optimal route distance"""
        if not self.trained:
            return None
        
        X_scaled = self.scaler.transform([route_features])
        return self.model.predict(X_scaled)[0]
    
    def save_model(self, filepath):
        """Save trained model"""
        with open(filepath, 'wb') as f:
            pickle.dump((self.model, self.scaler), f)
    
    def load_model(self, filepath):
        """Load trained model"""
        with open(filepath, 'rb') as f:
            self.model, self.scaler = pickle.load(f)
        self.trained = True
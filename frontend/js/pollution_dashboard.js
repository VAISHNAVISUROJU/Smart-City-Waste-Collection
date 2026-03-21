class PollutionDashboard {
    constructor() {
        this.pollutionChart = null;
        this.complianceChart = null;
    }
    
    async loadPollutionData(vehicles) {
        try {
            const response = await fetch('/api/v1/pollution/status', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ vehicles })
            });
            
            const data = await response.json();
            
            if (data.status === 'success') {
                this.displayMetrics(data.pollution_report);
                this.displayCharts(data.pollution_report);
                this.displayRecommendations(data.pollution_report);
                this.displayHighEmissionVehicles(data.pollution_report);
            }
        } catch (error) {
            console.error('Error loading pollution data:', error);
        }
    }
    
    displayMetrics(report) {
        const score = report.fleet_emissions_score;
        
        document.getElementById('emissions-score').textContent = score.score;
        document.getElementById('emissions-grade').textContent = score.grade;
        document.getElementById('compliant-count').textContent = report.compliant_vehicles;
        document.getElementById('non-compliant-count').textContent = report.non_compliant_vehicles;
        document.getElementById('compliant-percent').textContent = report.compliance_rate_percent + '%';
        document.getElementById('non-compliant-percent').textContent = 
            (100 - report.compliance_rate_percent).toFixed(2) + '%';
        document.getElementById('avg-pollution').textContent = 
            score.average_pollution_level + ' μg/m³';
    }
    
    displayCharts(report) {
        const score = report.fleet_emissions_score;
        
        // Compliance Chart
        const complianceCtx = document.getElementById('vehicleComplianceChart').getContext('2d');
        this.complianceChart = new Chart(complianceCtx, {
            type: 'doughnut',
            data: {
                labels: ['Compliant', 'Non-Compliant'],
                datasets: [{
                    data: [report.compliant_vehicles, report.non_compliant_vehicles],
                    backgroundColor: ['#27ae60', '#e74c3c']
                }]
            }
        });
        
        // Pollution Distribution Chart
        const distributionCtx = document.getElementById('pollutionDistributionChart').getContext('2d');
        this.pollutionChart = new Chart(distributionCtx, {
            type: 'bar',
            data: {
                labels: ['Excellent\n(0-75)', 'Good\n(75-100)', 'Moderate\n(100-125)', 'Poor\n(125-150)', 'Critical\n(150+)'],
                datasets: [{
                    label: 'Number of Vehicles',
                    data: report.pollution_distribution || [0, 0, 0, 0, 0],
                    backgroundColor: ['#27ae60', '#f1c40f', '#f39c12', '#e74c3c', '#c0392b']
                }]
            }
        });
    }
    
    displayRecommendations(report) {
        const container = document.getElementById('recommendations-list');
        container.innerHTML = '';
        
        report.recommendations.forEach(rec => {
            const div = document.createElement('div');
            div.className = `recommendation ${rec.priority.toLowerCase()}`;
            div.innerHTML = `
                <h4>${rec.action}</h4>
                <p>${rec.details}</p>
                <span class="priority ${rec.priority.toLowerCase()}">${rec.priority}</span>
            `;
            container.appendChild(div);
        });
    }
    
    displayHighEmissionVehicles(report) {
        const tbody = document.querySelector('#high-emission-table tbody');
        tbody.innerHTML = '';
        
        report.high_emission_vehicles.forEach(vehicle => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${vehicle.vehicle_id}</td>
                <td>${vehicle.type}</td>
                <td>${vehicle.pollution_level} μg/m³</td>
                <td><span class="urgency ${vehicle.maintenance_urgency.toLowerCase()}">${vehicle.maintenance_urgency}</span></td>
            `;
            tbody.appendChild(row);
        });
    }
}

// Initialize
const pollutionDashboard = new PollutionDashboard();
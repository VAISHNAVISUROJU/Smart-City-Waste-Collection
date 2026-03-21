let systemData = {
    bins: [],
    prioritizedBins: [],
    vehicles: [],
    selectedVehicles: [],
    workers: [],
    assignments: [],
    routes: [],
    metrics: {
        total_distance: 0,
        total_fuel_consumed: 0,
        total_emissions: 0,
        average_workload: 0,
        vehicle_count: 0,
        route_count: 0
    },
    dataSource: 'custom'
};

document.addEventListener('DOMContentLoaded', () => {
    bindDataModeToggle();
    checkApiHealth();
    markAllStepsPending();
    updateDashboard();
    renderRouteSummary(systemData.routes);
    renderPerformanceSummary(systemData.metrics);
    appendLog('Interface initialized. Ready for evaluation.', 'info');
});

function bindDataModeToggle() {
    const radios = document.querySelectorAll('input[name="data_mode"]');
    const customInputs = document.getElementById('custom-inputs');
    radios.forEach((radio) => {
        radio.addEventListener('change', () => {
            const customMode = getSelectedDataMode() === 'custom';
            customInputs.style.display = customMode ? 'grid' : 'none';
        });
    });
}

function getSelectedDataMode() {
    const selected = document.querySelector('input[name="data_mode"]:checked');
    return selected ? selected.value : 'custom';
}

function markAllStepsPending() {
    for (let i = 1; i <= 8; i += 1) {
        setStepStatus(i, false);
    }
}

function setStepStatus(stepNumber, isDone) {
    const element = document.getElementById(`step-${stepNumber}`);
    if (!element) {
        return;
    }

    element.textContent = isDone ? 'Completed' : 'Pending';
    element.classList.remove('done', 'pending');
    element.classList.add(isDone ? 'done' : 'pending');
}

function appendLog(message, type = 'info') {
    const log = document.getElementById('execution-log');
    if (!log) {
        return;
    }

    const now = new Date().toLocaleTimeString();
    const line = document.createElement('div');
    line.className = `log-item ${type}`;
    line.textContent = `[${now}] ${message}`;
    log.prepend(line);
}

function setFeedback(message) {
    const feedback = document.getElementById('action-feedback');
    if (feedback) {
        feedback.textContent = message;
    }
}

function toNumber(value) {
    const number = Number(value);
    return Number.isFinite(number) ? number : 0;
}

function formatMetric(value) {
    return toNumber(value).toFixed(2);
}

async function postJson(url, payload) {
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.message || `Request failed with status ${response.status}`);
    }

    return data;
}

async function checkApiHealth() {
    const statusElement = document.getElementById('api-status');
    try {
        const response = await fetch('/api/health');
        const data = await response.json();

        if (!statusElement) {
            return;
        }

        if (data.status === 'healthy') {
            statusElement.textContent = '✅ Connected';
            statusElement.style.color = '#86efac';
        } else {
            statusElement.textContent = '⚠️ Unhealthy';
            statusElement.style.color = '#fde68a';
        }
    } catch (error) {
        if (statusElement) {
            statusElement.textContent = '❌ Connection Error';
            statusElement.style.color = '#fca5a5';
        }
    }
}

function renderRouteSummary(routes) {
    const routeSummary = document.getElementById('route-summary');
    if (!routeSummary) {
        return;
    }

    if (!routes || routes.length === 0) {
        routeSummary.innerHTML = '<p>No routes available. Run optimization to view route details.</p>';
        return;
    }

    let html = '<table class="route-summary-table"><thead><tr><th>Route ID</th><th>Vehicle</th><th>Bins</th><th>Distance (km)</th><th>Fuel (L)</th><th>CO₂ (kg)</th></tr></thead><tbody>';
    routes.forEach((route) => {
        html += `<tr><td>${route.route_id || '-'}</td><td>${route.vehicle_id || '-'}</td><td>${toNumber(route.bins_count)}</td><td>${formatMetric(route.distance_km)}</td><td>${formatMetric(route.fuel_consumed_liters)}</td><td>${formatMetric(route.emissions_kg_co2)}</td></tr>`;
    });
    html += '</tbody></table>';

    routeSummary.innerHTML = html;
}

function renderPerformanceSummary(metrics) {
    const performanceSummary = document.getElementById('performance-summary');
    if (!performanceSummary) {
        return;
    }

    performanceSummary.innerHTML = `
        <table class="route-summary-table">
            <thead><tr><th>Metric</th><th>Value</th></tr></thead>
            <tbody>
                <tr><td>Total Distance</td><td>${formatMetric(metrics.total_distance)} km</td></tr>
                <tr><td>Total Fuel Consumed</td><td>${formatMetric(metrics.total_fuel_consumed)} liters</td></tr>
                <tr><td>Total CO₂ Emissions</td><td>${formatMetric(metrics.total_emissions)} kg</td></tr>
                <tr><td>Average Worker Workload</td><td>${formatMetric(metrics.average_workload)} hours</td></tr>
                <tr><td>Vehicle Count</td><td>${toNumber(metrics.vehicle_count)}</td></tr>
                <tr><td>Route Count</td><td>${toNumber(metrics.route_count)}</td></tr>
            </tbody>
        </table>
    `;
}

function updateDashboard() {
    const metricBins = document.getElementById('metric-bins');
    const metricPriorityBins = document.getElementById('metric-priority-bins');
    const metricSelectedVehicles = document.getElementById('metric-selected-vehicles');
    const metricAssignments = document.getElementById('metric-assignments');
    const metricRoutes = document.getElementById('metric-routes');
    const metricDistance = document.getElementById('metric-distance');
    const metricFuel = document.getElementById('metric-fuel');
    const metricEmissions = document.getElementById('metric-emissions');

    if (metricBins) metricBins.textContent = systemData.bins.length;
    if (metricPriorityBins) metricPriorityBins.textContent = systemData.prioritizedBins.length;
    if (metricSelectedVehicles) metricSelectedVehicles.textContent = systemData.selectedVehicles.length;
    if (metricAssignments) metricAssignments.textContent = systemData.assignments.length;
    if (metricRoutes) metricRoutes.textContent = systemData.routes.length;
    if (metricDistance) metricDistance.textContent = formatMetric(systemData.metrics.total_distance);
    if (metricFuel) metricFuel.textContent = formatMetric(systemData.metrics.total_fuel_consumed);
    if (metricEmissions) metricEmissions.textContent = formatMetric(systemData.metrics.total_emissions);
}

function validateDataLoaded() {
    if (systemData.bins.length === 0 || systemData.vehicles.length === 0 || systemData.workers.length === 0) {
        setFeedback('Please generate/load input data first.');
        appendLog('Operation blocked: missing bins, vehicles, or workers.', 'error');
        return false;
    }

    return true;
}

async function loadGHMCRealData() {
    setFeedback('Loading GHMC-style demo data...');
    appendLog('Loading GHMC-style demo data from backend.', 'info');

    try {
        const response = await fetch('/api/data/generate-ghmc');
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.message || `Request failed with status ${response.status}`);
        }

        systemData.bins = data.bins || [];
        systemData.vehicles = data.vehicles || [];
        systemData.workers = data.workers || [];
        systemData.dataSource = data.data_source || 'ghmc_simulated';
        systemData.prioritizedBins = [];
        systemData.selectedVehicles = [];
        systemData.assignments = [];
        systemData.routes = [];
        systemData.metrics = {
            total_distance: 0,
            total_fuel_consumed: 0,
            total_emissions: 0,
            average_workload: 0,
            vehicle_count: systemData.vehicles.length,
            route_count: 0
        };

        renderRouteSummary(systemData.routes);
        renderPerformanceSummary(systemData.metrics);
        markAllStepsPending();
        setStepStatus(1, true);
        updateDashboard();

        setFeedback(`GHMC-style demo data loaded (${systemData.bins.length} bins, ${systemData.vehicles.length} vehicles, ${systemData.workers.length} workers).`);
        appendLog('Step 1 completed: input data loaded (GHMC mode).', 'success');
    } catch (error) {
        setFeedback(error.message);
        appendLog(`Failed to load GHMC data: ${error.message}`, 'error');
    }
}

async function generateData() {
    const mode = getSelectedDataMode();
    if (mode === 'ghmc') {
        await loadGHMCRealData();
        return;
    }

    const payload = {
        num_bins: toNumber(document.getElementById('num_bins')?.value),
        num_vehicles: toNumber(document.getElementById('num_vehicles')?.value),
        num_workers: toNumber(document.getElementById('num_workers')?.value)
    };

    setFeedback('Generating custom simulation data...');
    appendLog(`Generating custom data (${payload.num_bins} bins, ${payload.num_vehicles} vehicles, ${payload.num_workers} workers).`, 'info');

    try {
        const data = await postJson('/api/data/generate', payload);

        systemData.bins = data.bins || [];
        systemData.vehicles = data.vehicles || [];
        systemData.workers = data.workers || [];
        systemData.dataSource = 'custom';
        systemData.prioritizedBins = [];
        systemData.selectedVehicles = [];
        systemData.assignments = [];
        systemData.routes = [];
        systemData.metrics = {
            total_distance: 0,
            total_fuel_consumed: 0,
            total_emissions: 0,
            average_workload: 0,
            vehicle_count: systemData.vehicles.length,
            route_count: 0
        };

        renderRouteSummary(systemData.routes);
        renderPerformanceSummary(systemData.metrics);
        markAllStepsPending();
        setStepStatus(1, true);
        updateDashboard();

        setFeedback(`Custom data generated (${systemData.bins.length} bins, ${systemData.vehicles.length} vehicles, ${systemData.workers.length} workers).`);
        appendLog('Step 1 completed: input data generated (custom mode).', 'success');
    } catch (error) {
        setFeedback(error.message);
        appendLog(`Custom data generation failed: ${error.message}`, 'error');
    }
}

async function analyzeZones() {
    if (!validateDataLoaded()) {
        return;
    }

    setFeedback('Analyzing zones and prioritizing bins...');
    appendLog('Running zone analysis for steps 2 and 3.', 'info');

    try {
        const data = await postJson('/api/zones/analyze', { bins: systemData.bins });

        systemData.prioritizedBins = data.prioritized_bins || [];
        setStepStatus(2, true);
        setStepStatus(3, true);
        updateDashboard();

        setFeedback(`Zone analysis complete: ${systemData.prioritizedBins.length} prioritized bins identified.`);
        appendLog('Step 2 completed: city zones divided for planning.', 'success');
        appendLog('Step 3 completed: high fill-level bins prioritized.', 'success');
    } catch (error) {
        setFeedback(error.message);
        appendLog(`Zone analysis failed: ${error.message}`, 'error');
    }
}

async function optimizeRoutes() {
    if (!validateDataLoaded()) {
        return;
    }

    setFeedback('Optimizing routes, selecting vehicles, assigning workers, and preparing dashboard route summary...');
    appendLog('Running optimization for steps 4 to 7.', 'info');

    try {
        const data = await postJson('/api/routes/optimize', {
            bins: systemData.bins,
            vehicles: systemData.vehicles,
            workers: systemData.workers
        });

        systemData.prioritizedBins = systemData.prioritizedBins.length
            ? systemData.prioritizedBins
            : systemData.bins.slice(0, toNumber(data.prioritized_bins_count));
        systemData.routes = data.routes || [];
        systemData.selectedVehicles = data.selected_vehicles || [];
        systemData.assignments = data.assignments || [];
        systemData.metrics.route_count = systemData.routes.length;
        systemData.metrics.vehicle_count = systemData.vehicles.length;

        renderRouteSummary(systemData.routes);

        setStepStatus(4, true);
        setStepStatus(5, true);
        setStepStatus(6, true);
        setStepStatus(7, true);
        updateDashboard();

        setFeedback(`Optimization complete: ${systemData.routes.length} routes, ${systemData.selectedVehicles.length} selected vehicles, ${systemData.assignments.length} worker assignments.`);
        appendLog('Step 4 completed: prioritized bins clustered into optimized routes (K-Means).', 'success');
        appendLog('Step 5 completed: suitable vehicles selected by constraints.', 'success');
        appendLog('Step 6 completed: workers assigned by capability.', 'success');
        appendLog('Step 7 completed: routes visualized in dashboard summary.', 'success');
    } catch (error) {
        setFeedback(error.message);
        appendLog(`Route optimization failed: ${error.message}`, 'error');
    }
}

async function getAnalytics() {
    if (systemData.routes.length === 0) {
        setFeedback('Please optimize routes first.');
        appendLog('Performance evaluation blocked: no routes available.', 'error');
        return;
    }

    setFeedback('Calculating performance metrics (distance, fuel, emissions, workload)...');
    appendLog('Running performance evaluation for step 8.', 'info');

    try {
        const data = await postJson('/api/analytics/performance', {
            routes: systemData.routes,
            vehicles: systemData.vehicles,
            workers: systemData.workers
        });

        systemData.metrics = data.metrics || systemData.metrics;
        setStepStatus(8, true);
        updateDashboard();
        renderPerformanceSummary(systemData.metrics);

        setFeedback('Performance evaluation completed and summary updated.');
        appendLog('Step 8 completed: system performance evaluated.', 'success');
    } catch (error) {
        setFeedback(error.message);
        appendLog(`Performance evaluation failed: ${error.message}`, 'error');
    }
}

async function runFullWorkflow() {
    const mode = getSelectedDataMode();
    const payload = {
        use_ghmc_data: mode === 'ghmc',
        num_bins: toNumber(document.getElementById('num_bins')?.value),
        num_vehicles: toNumber(document.getElementById('num_vehicles')?.value),
        num_workers: toNumber(document.getElementById('num_workers')?.value)
    };

    setFeedback('Running full workflow from data generation to performance evaluation...');
    appendLog(`Starting one-click workflow (${mode} mode).`, 'info');

    try {
        const data = await postJson('/api/workflow/run', payload);

        systemData.bins = data.bins || [];
        systemData.vehicles = data.vehicles || [];
        systemData.workers = data.workers || [];
        systemData.prioritizedBins = data.prioritized_bins || [];
        systemData.selectedVehicles = data.selected_vehicles || [];
        systemData.assignments = data.assignments || [];
        systemData.routes = data.routes || [];
        systemData.metrics = data.metrics || systemData.metrics;

        renderRouteSummary(systemData.routes);
        renderPerformanceSummary(systemData.metrics);

        for (let i = 1; i <= 8; i += 1) {
            setStepStatus(i, true);
        }

        updateDashboard();
        setFeedback('Full workflow completed successfully.');
        appendLog('Workflow completed end-to-end. All mandatory points covered.', 'success');
    } catch (error) {
        setFeedback(error.message);
        appendLog(`Full workflow failed: ${error.message}`, 'error');
    }
}

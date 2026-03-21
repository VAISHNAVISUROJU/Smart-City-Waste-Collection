let zoneState = {
    zone: null,
    routes: [],
    mapData: { routes: [] },
    operations: null,
    selectedCircle: 'all',
    tableDisplayLimit: 'all',
    mapRouteLimit: 'all'
};

const MAP_BASE_VIEWBOX = { x: 0, y: 0, width: 800, height: 360 };
let currentMapViewBox = { ...MAP_BASE_VIEWBOX };
let mapDragging = false;
let dragStart = null;
let leafletMap = null;
let leafletLayerGroup = null;
let leafletLastBounds = null;

function setFeedback(message) {
    const feedback = document.getElementById('zone-feedback');
    if (feedback) {
        feedback.textContent = message;
    }
}

function toNumber(value) {
    const number = Number(value);
    return Number.isFinite(number) ? number : 0;
}

function format(value) {
    return toNumber(value).toFixed(2);
}

function applyDisplayLimit(items, limitValue) {
    const source = Array.isArray(items) ? items : [];
    if (!source.length) {
        return [];
    }

    const normalized = String(limitValue || 'all').trim().toLowerCase();
    if (normalized === 'all') {
        return source.slice();
    }

    const numericLimit = Number(normalized);
    if (!Number.isFinite(numericLimit) || numericLimit <= 0) {
        return source.slice();
    }

    return source.slice(0, Math.min(source.length, Math.floor(numericLimit)));
}

function getSelectValue(selectId, fallback = 'all') {
    const element = document.getElementById(selectId);
    if (!element) {
        return fallback;
    }
    return element.value || fallback;
}

function syncDisplayLimitControls() {
    const listSelect = document.getElementById('list-display-limit');
    if (listSelect) {
        listSelect.value = zoneState.tableDisplayLimit;
    }

    const mapSelect = document.getElementById('map-route-limit');
    if (mapSelect) {
        mapSelect.value = zoneState.mapRouteLimit;
    }
}

async function loadZoneData() {
    try {
        const response = await fetch(`/api/zones/${window.ZONE_ID}/data`);
        const data = await response.json();
        if (!response.ok || data.status !== 'success') {
            throw new Error(data.message || 'Unable to load zone data');
        }

        zoneState.zone = data.zone;
        zoneState.operations = null;
        zoneState.selectedCircle = 'all';
        renderZone();
        await renderMap([]);
        renderOperationsSummary();
        populateCircleFilter([]);
        renderRoutesTable([], 0);
        initializeMapInteractions();
        syncDisplayLimitControls();
        setFeedback('Zone data loaded. Simulate bin data and run optimization.');
    } catch (error) {
        setFeedback(error.message);
    }
}

function renderZone() {
    if (!zoneState.zone) {
        return;
    }

    const zone = zoneState.zone;
    const title = document.getElementById('zone-title');
    if (title) {
        title.textContent = `Zone ${zone.zone_id}: ${zone.zone_name}`;
    }

    const binsCount = document.getElementById('zone-bins-count');
    const vehiclesCount = document.getElementById('zone-vehicles-count');
    const totalQuantity = document.getElementById('zone-total-quantity');

    if (binsCount) binsCount.textContent = zone.bins.length;
    if (vehiclesCount) vehiclesCount.textContent = zone.vehicles.length;
    if (totalQuantity) totalQuantity.textContent = format(zone.bins.reduce((sum, bin) => sum + toNumber(bin.quantity_kg), 0));

    renderBinsTable(zone.bins);
    renderVehiclesTable(zone.vehicles, zoneState.routes || []);
}

function renderBinsTable(bins) {
    const binsTable = document.getElementById('bins-table');
    if (!binsTable) {
        return;
    }

    const previewBins = applyDisplayLimit(bins || [], zoneState.tableDisplayLimit);
    const remaining = Math.max(0, (bins || []).length - previewBins.length);

    binsTable.innerHTML = `
        <table class="route-summary-table">
            <thead>
                <tr>
                    <th>Bin ID</th>
                    <th>Capacity</th>
                    <th>Quantity (kg)</th>
                    <th>Fill Level</th>
                </tr>
            </thead>
            <tbody>
                ${previewBins.map((bin) => `
                    <tr>
                        <td>${bin.bin_id}</td>
                        <td>${bin.capacity_liters}</td>
                        <td>${format(bin.quantity_kg)}</td>
                        <td>${format(bin.fill_level)}</td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
        <p class="table-preview-note">Showing ${previewBins.length} of ${(bins || []).length} bins${remaining ? ` (${remaining} more hidden)` : ''}.</p>
    `;
}

function renderVehiclesTable(vehicles, routes = []) {
    const vehiclesTable = document.getElementById('vehicles-table');
    if (!vehiclesTable) {
        return;
    }

    const selectedVehicleIds = new Set((routes || []).map((route) => route.vehicle_id));
    const previewVehicles = applyDisplayLimit(vehicles || [], zoneState.tableDisplayLimit);
    const remaining = Math.max(0, (vehicles || []).length - previewVehicles.length);

    vehiclesTable.innerHTML = `
        <table class="route-summary-table">
            <thead>
                <tr>
                    <th>Vehicle ID</th>
                    <th>Type</th>
                    <th>Carrying Limit (kg)</th>
                    <th>Pollution</th>
                    <th>Color</th>
                </tr>
            </thead>
            <tbody>
                ${previewVehicles.map((vehicle) => {
                    const isSelected = selectedVehicleIds.has(vehicle.vehicle_id);
                    return `
                    <tr>
                        <td>${vehicle.vehicle_id}</td>
                        <td>${vehicle.type}</td>
                        <td>${vehicle.carrying_limit_kg}</td>
                        <td>${vehicle.pollution_level}</td>
                        <td>${isSelected ? `<span class="vehicle-color-dot" style="background:${vehicle.color}"></span>${vehicle.color}` : '—'}</td>
                    </tr>
                `;
                }).join('')}
            </tbody>
        </table>
        <p class="table-preview-note">Showing ${previewVehicles.length} of ${(vehicles || []).length} vehicles${remaining ? ` (${remaining} more hidden)` : ''}.</p>
    `;
}

async function simulateBins() {
    try {
        const response = await fetch(`/api/zones/${window.ZONE_ID}/simulate-bins`, {
            method: 'POST'
        });

        const data = await response.json();
        if (!response.ok || data.status !== 'success') {
            throw new Error(data.message || 'Unable to simulate bin data');
        }

        zoneState.zone = data.zone;
        zoneState.operations = null;
        zoneState.selectedCircle = 'all';
        renderZone();
        populateCircleFilter([]);
        renderRoutesTable([], 0);
        await renderMap([]);
        renderOperationsSummary();
        setFeedback('Bin data simulated successfully.');
    } catch (error) {
        setFeedback(error.message);
    }
}

async function runZoneOptimization() {
    try {
        const payload = { simulate_bins: true };
        const response = await fetch(`/api/zones/${window.ZONE_ID}/optimize`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await response.json();
        if (!response.ok || data.status !== 'success') {
            throw new Error(data.message || 'Zone optimization failed');
        }

        zoneState.zone = data.zone;
        zoneState.routes = data.routes || [];
        zoneState.mapData = data.map_data || { routes: [] };
        zoneState.operations = {
            dailyTargetMt: toNumber(data.daily_target_mt),
            secondaryCollectedMt: toNumber(data.secondary_collected_mt),
            transferStationsZone: toNumber(data.transfer_stations_count_zone),
            transferStationsCity: toNumber(data.transfer_stations_count_city),
            destinationName: data.tertiary_destination?.name || '-'
        };
        const routedBinsCount = toNumber(data.routed_bins_count);

        renderZone();
        populateCircleFilter(zoneState.routes);
        await refreshRouteAndMapViews();
        renderOperationsSummary();
        setFeedback(`Optimization complete. Routed bins: ${routedBinsCount}. Generated ${zoneState.routes.length} routes.`);
    } catch (error) {
        setFeedback(error.message);
    }
}

function renderRoutesTable(routes, totalCount = routes.length) {
    const routesTable = document.getElementById('routes-table');
    if (!routesTable) {
        return;
    }

    if (!totalCount) {
        routesTable.innerHTML = '<p>No routes generated.</p>';
        return;
    }

    const previewRoutes = applyDisplayLimit(routes || [], zoneState.tableDisplayLimit);
    const remaining = Math.max(0, totalCount - previewRoutes.length);

    routesTable.innerHTML = `
        <table class="route-summary-table">
            <thead>
                <tr>
                    <th>Route</th>
                    <th>Circle</th>
                    <th>Phase</th>
                    <th>Vehicle</th>
                    <th>Bins</th>
                    <th>Distance (km)</th>
                    <th>Fuel (L)</th>
                    <th>CO2 (kg)</th>
                </tr>
            </thead>
            <tbody>
                ${previewRoutes.map((route) => `
                    <tr>
                        <td>${route.route_id}</td>
                        <td>${getRouteCircleLabel(route)}</td>
                        <td>${route.route_phase || 'primary'}</td>
                        <td><span class="vehicle-color-dot" style="background:${route.vehicle_color || '#2563EB'}"></span>${route.vehicle_id}</td>
                        <td>${route.bins_count}</td>
                        <td>${format(route.distance_km)}</td>
                        <td>${format(route.fuel_consumed_liters)}</td>
                        <td>${format(route.emissions_kg_co2)}</td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
        <p class="table-preview-note">Showing ${previewRoutes.length} of ${totalCount} routes${remaining ? ` (${remaining} more hidden)` : ''}.</p>
    `;
}

function getRouteCircleLabels(route) {
    if (!route) {
        return [];
    }

    const derivedFromBins = getRouteCircleFromBins(route);

    if (route.route_phase === 'secondary') {
        const circle = route.circle_name || route.transfer_station_circle || derivedFromBins || 'Unassigned';
        return [circle];
    }

    if (Array.isArray(route.source_circles) && route.source_circles.length) {
        const cleanCircles = route.source_circles.filter((label) => {
            const value = normalizeCircleName(label);
            return Boolean(value) && value !== 'unknown circle' && value !== 'unknown';
        });
        if (cleanCircles.length) {
            return cleanCircles;
        }
    }

    if (route.circle_name) {
        return [route.circle_name];
    }

    if (derivedFromBins) {
        return [derivedFromBins];
    }

    return ['Unassigned'];
}

function getRouteCircleFromBins(route) {
    if (!route || !Array.isArray(route.bins) || !zoneState.zone?.bins) {
        return '';
    }

    const binLookup = new Map(zoneState.zone.bins.map((bin) => [bin.bin_id, bin]));
    for (const binId of route.bins) {
        const circle = (binLookup.get(binId)?.circle_name || '').trim();
        if (circle) {
            return circle;
        }
    }
    return '';
}

function getRouteCircleLabel(route) {
    return getRouteCircleLabels(route).join(', ');
}

function normalizeCircleName(value) {
    return String(value || '').trim().toLowerCase();
}

function getFilteredRoutes(routes) {
    const selected = normalizeCircleName(zoneState.selectedCircle);
    const source = routes || [];
    if (!selected || selected === 'all') {
        return source.slice().sort((a, b) => getRouteCircleLabel(a).localeCompare(getRouteCircleLabel(b)));
    }

    return source
        .filter((route) => getRouteCircleLabels(route).some((label) => normalizeCircleName(label) === selected))
        .sort((a, b) => getRouteCircleLabel(a).localeCompare(getRouteCircleLabel(b)));
}

function getMapRoutesForDisplayed(displayedRoutes) {
    const routeIds = new Set((displayedRoutes || []).map((route) => route.route_id));
    const mappedRoutes = (zoneState.mapData.routes || []).filter((route) => routeIds.has(route.route_id));

    if (mappedRoutes.length === routeIds.size) {
        return mappedRoutes;
    }

    return (displayedRoutes || []).map((route) => ({
        route_id: route.route_id,
        vehicle_id: route.vehicle_id,
        route_color: route.vehicle_color || '#2563EB',
        waypoints: route.waypoints || [],
        road_path: route.waypoints || []
    }));
}

function getRoutedBinIdsForDisplayed(mapRoutes) {
    const routeIdSet = new Set((mapRoutes || []).map((route) => route.route_id));
    const binIds = new Set();

    (zoneState.routes || []).forEach((route) => {
        if (!routeIdSet.has(route.route_id)) {
            return;
        }
        (route.bins || []).forEach((binId) => {
            if (binId) {
                binIds.add(binId);
            }
        });
    });

    return binIds;
}

function buildCircleOverlayPoints(routes = []) {
    if (!zoneState.zone?.bins) {
        return [];
    }

    const circleGroups = {};
    zoneState.zone.bins.forEach((binItem) => {
        const circleName = (binItem.circle_name || '').trim();
        if (!circleName) {
            return;
        }
        if (!circleGroups[circleName]) {
            circleGroups[circleName] = [];
        }
        circleGroups[circleName].push(binItem);
    });

    // Prefer backend-provided circle centers from optimized routes; fallback to centroid from bins.
    const routeCenters = new Map();
    (routes || []).forEach((route) => {
        const circleName = (route.circle_name || '').trim();
        const center = route.circle_center || null;
        const lat = toNumber(center?.lat);
        const lng = toNumber(center?.lng);

        if (!circleName || !Number.isFinite(lat) || !Number.isFinite(lng) || routeCenters.has(circleName)) {
            return;
        }
        routeCenters.set(circleName, { lat, lng });
    });

    return Object.entries(circleGroups)
        .map(([circleName, bins]) => {
            if (!bins.length) {
                return null;
            }

            const backendCenter = routeCenters.get(circleName);
            let lat;
            let lng;

            if (backendCenter) {
                lat = backendCenter.lat;
                lng = backendCenter.lng;
            } else {
                lat = bins.reduce((sum, item) => sum + toNumber(item.latitude), 0) / bins.length;
                lng = bins.reduce((sum, item) => sum + toNumber(item.longitude), 0) / bins.length;
            }

            if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
                return null;
            }

            return {
                circleName,
                lat,
                lng,
                binsCount: bins.length,
            };
        })
        .filter(Boolean);
}

function populateCircleFilter(routes) {
    const select = document.getElementById('route-circle-filter');
    if (!select) {
        return;
    }

    const circles = new Set((zoneState.zone?.circles || []).filter(Boolean));

    if (!circles.size) {
        (routes || []).forEach((route) => {
            getRouteCircleLabels(route).forEach((label) => {
                const value = normalizeCircleName(label);
                if (!value || value === 'unknown circle' || value === 'unknown' || value === 'unassigned') {
                    return;
                }
                circles.add(label);
            });
        });
    }

    const sortedCircles = Array.from(circles).sort((a, b) => a.localeCompare(b));
    const previousValue = zoneState.selectedCircle || 'all';

    select.innerHTML = '<option value="all">All Circles</option>';
    sortedCircles.forEach((circle) => {
        const option = document.createElement('option');
        option.value = circle;
        option.textContent = circle;
        select.appendChild(option);
    });

    const stillValid = sortedCircles.some((circle) => normalizeCircleName(circle) === normalizeCircleName(previousValue));
    zoneState.selectedCircle = stillValid ? previousValue : 'all';
    select.value = zoneState.selectedCircle;
}

async function refreshRouteAndMapViews() {
    const filteredRoutes = getFilteredRoutes(zoneState.routes || []);
    const displayedMapRoutes = applyDisplayLimit(filteredRoutes, zoneState.mapRouteLimit);
    renderRoutesTable(filteredRoutes, filteredRoutes.length);
    await renderMap(getMapRoutesForDisplayed(displayedMapRoutes));
}

async function onCircleFilterChange() {
    const select = document.getElementById('route-circle-filter');
    zoneState.selectedCircle = select ? (select.value || 'all') : 'all';
    await refreshRouteAndMapViews();
}

async function onMapRouteLimitChange() {
    zoneState.mapRouteLimit = getSelectValue('map-route-limit', 'all');
    await refreshRouteAndMapViews();
}

async function onListDisplayLimitChange() {
    zoneState.tableDisplayLimit = getSelectValue('list-display-limit', 'all');
    renderZone();
    await refreshRouteAndMapViews();
}

function renderOperationsSummary() {
    const summary = document.getElementById('operations-summary');
    if (!summary) {
        return;
    }

    if (!zoneState.operations) {
        summary.style.display = 'none';
        return;
    }

    summary.style.display = 'block';
    const op = zoneState.operations;

    const dailyTarget = document.getElementById('op-daily-target');
    const secondaryCollected = document.getElementById('op-secondary-collected');
    const transferStations = document.getElementById('op-transfer-stations');
    const destination = document.getElementById('op-destination');

    if (dailyTarget) dailyTarget.textContent = format(op.dailyTargetMt);
    if (secondaryCollected) secondaryCollected.textContent = format(op.secondaryCollectedMt);
    if (transferStations) transferStations.textContent = `${op.transferStationsZone} / ${op.transferStationsCity}`;
    if (destination) destination.textContent = op.destinationName;
}

async function renderMap(routes) {
    if (window.L && document.getElementById('zone-map-leaflet')) {
        renderLeafletMap(routes);
    } else {
        renderFallbackMap(routes);
    }
    renderMapLegend(routes);
}

function initializeMapInteractions() {
    if (window.L && document.getElementById('zone-map-leaflet')) {
        const binToggle = document.getElementById('toggle-bin-points');
        const circleToggle = document.getElementById('toggle-circle-overlays');
        if (binToggle && !binToggle.dataset.bound) {
            binToggle.dataset.bound = 'true';
            binToggle.addEventListener('change', () => refreshRouteAndMapViews());
        }
        if (circleToggle && !circleToggle.dataset.bound) {
            circleToggle.dataset.bound = 'true';
            circleToggle.addEventListener('change', () => refreshRouteAndMapViews());
        }
        return;
    }

    const svg = document.getElementById('zone-map');
    const binToggle = document.getElementById('toggle-bin-points');
    const circleToggle = document.getElementById('toggle-circle-overlays');
    if (!svg || svg.dataset.mapInitialized === 'true') {
        return;
    }

    svg.dataset.mapInitialized = 'true';
    applyMapViewBox();

    svg.addEventListener('wheel', (event) => {
        event.preventDefault();
        const zoomFactor = event.deltaY < 0 ? 0.9 : 1.1;
        const minWidth = MAP_BASE_VIEWBOX.width * 0.4;
        const maxWidth = MAP_BASE_VIEWBOX.width * 2.5;

        let nextWidth = currentMapViewBox.width * zoomFactor;
        nextWidth = Math.max(minWidth, Math.min(maxWidth, nextWidth));
        const widthRatio = nextWidth / currentMapViewBox.width;
        const nextHeight = currentMapViewBox.height * widthRatio;

        const centerX = currentMapViewBox.x + currentMapViewBox.width / 2;
        const centerY = currentMapViewBox.y + currentMapViewBox.height / 2;

        currentMapViewBox.width = nextWidth;
        currentMapViewBox.height = nextHeight;
        currentMapViewBox.x = centerX - nextWidth / 2;
        currentMapViewBox.y = centerY - nextHeight / 2;
        applyMapViewBox();
    });

    svg.addEventListener('mousedown', (event) => {
        mapDragging = true;
        dragStart = { clientX: event.clientX, clientY: event.clientY };
    });

    svg.addEventListener('mousemove', (event) => {
        if (!mapDragging || !dragStart) {
            return;
        }

        const rect = svg.getBoundingClientRect();
        const dxPixels = event.clientX - dragStart.clientX;
        const dyPixels = event.clientY - dragStart.clientY;

        currentMapViewBox.x -= (dxPixels / rect.width) * currentMapViewBox.width;
        currentMapViewBox.y -= (dyPixels / rect.height) * currentMapViewBox.height;

        dragStart = { clientX: event.clientX, clientY: event.clientY };
        applyMapViewBox();
    });

    const endDrag = () => {
        mapDragging = false;
        dragStart = null;
    };
    svg.addEventListener('mouseup', endDrag);
    svg.addEventListener('mouseleave', endDrag);

    if (binToggle) {
        binToggle.addEventListener('change', () => refreshRouteAndMapViews());
    }
    if (circleToggle) {
        circleToggle.addEventListener('change', () => refreshRouteAndMapViews());
    }
}

function applyMapViewBox() {
    const svg = document.getElementById('zone-map');
    if (!svg) {
        return;
    }
    svg.setAttribute(
        'viewBox',
        `${currentMapViewBox.x} ${currentMapViewBox.y} ${currentMapViewBox.width} ${currentMapViewBox.height}`
    );
}

function resetMapView() {
    if (leafletMap) {
        if (leafletLastBounds && leafletLastBounds.isValid()) {
            leafletMap.fitBounds(leafletLastBounds, { padding: [20, 20] });
        } else if (zoneState.zone?.center) {
            leafletMap.setView([toNumber(zoneState.zone.center.lat), toNumber(zoneState.zone.center.lng)], 12);
        } else {
            leafletMap.setView([17.4, 78.5], 11);
        }
        return;
    }

    currentMapViewBox = { ...MAP_BASE_VIEWBOX };
    applyMapViewBox();
}

function renderLeafletMap(routes) {
    const mapDiv = document.getElementById('zone-map-leaflet');
    const fallbackSvg = document.getElementById('zone-map');
    if (!mapDiv) {
        renderFallbackMap(routes);
        return;
    }

    mapDiv.style.display = 'block';
    if (fallbackSvg) {
        fallbackSvg.style.display = 'none';
    }

    if (!leafletMap) {
        leafletMap = L.map(mapDiv, { zoomControl: true }).setView([17.4, 78.5], 11);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; OpenStreetMap contributors',
            maxZoom: 19
        }).addTo(leafletMap);
        leafletLayerGroup = L.layerGroup().addTo(leafletMap);
    }

    if (leafletLayerGroup) {
        leafletLayerGroup.clearLayers();
    }

    const boundsPoints = [];
    const routedBinIds = getRoutedBinIdsForDisplayed(routes);

    (routes || []).forEach((route) => {
        const color = route.route_color || '#2563EB';
        const pathPoints = (route.road_path && route.road_path.length) ? route.road_path : (route.waypoints || []);
        const latLngs = pathPoints
            .map((point) => [toNumber(point.lat), toNumber(point.lng)])
            .filter(([lat, lng]) => Number.isFinite(lat) && Number.isFinite(lng));

        if (latLngs.length >= 2) {
            L.polyline(latLngs, { color, weight: 4, opacity: 0.85 }).addTo(leafletLayerGroup);
            boundsPoints.push(...latLngs);
        }

        (route.waypoints || []).forEach((point) => {
            const lat = toNumber(point.lat);
            const lng = toNumber(point.lng);
            if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
                return;
            }
            boundsPoints.push([lat, lng]);
            L.circleMarker([lat, lng], {
                radius: 4,
                color,
                weight: 2,
                fillColor: color,
                fillOpacity: 0.8
            }).addTo(leafletLayerGroup);
        });
    });

    const showBinPoints = document.getElementById('toggle-bin-points')?.checked !== false;
    if (showBinPoints && zoneState.zone?.bins) {
        zoneState.zone.bins.forEach((binItem) => {
            if (!routedBinIds.has(binItem.bin_id)) {
                return;
            }
            const lat = toNumber(binItem.latitude);
            const lng = toNumber(binItem.longitude);
            if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
                return;
            }
            boundsPoints.push([lat, lng]);
            L.circleMarker([lat, lng], {
                radius: 3,
                color: '#111827',
                weight: 1,
                fillColor: '#111827',
                fillOpacity: 0.65
            }).addTo(leafletLayerGroup);
        });
    }

    const showCircleOverlays = document.getElementById('toggle-circle-overlays')?.checked !== false;
    if (showCircleOverlays && zoneState.zone?.bins) {
        const circleOverlayPoints = buildCircleOverlayPoints(routes);
        circleOverlayPoints.forEach((item) => {
            const radiusMeters = Math.max(120, Math.min(260, Math.sqrt(item.binsCount) * 14));

            boundsPoints.push([item.lat, item.lng]);
            L.circle([item.lat, item.lng], {
                radius: radiusMeters,
                color: '#64748b',
                weight: 1.5,
                fill: false,
                dashArray: '4 4'
            }).addTo(leafletLayerGroup).bindTooltip(item.circleName, { direction: 'top' });
        });
    }

    if (boundsPoints.length) {
        leafletLastBounds = L.latLngBounds(boundsPoints);
        if (leafletLastBounds.isValid()) {
            leafletMap.fitBounds(leafletLastBounds, { padding: [20, 20] });
        }
    }
}

function renderFallbackMap(routes) {
    const svg = document.getElementById('zone-map');
    if (!svg) {
        return;
    }

    svg.innerHTML = '';
    if (!routes || routes.length === 0) {
        return;
    }

    const allPoints = routes.flatMap((route) => route.waypoints || []);
    if (!allPoints.length) {
        return;
    }

    const latitudes = allPoints.map((point) => toNumber(point.lat));
    const longitudes = allPoints.map((point) => toNumber(point.lng));

    const minLat = Math.min(...latitudes);
    const maxLat = Math.max(...latitudes);
    const minLng = Math.min(...longitudes);
    const maxLng = Math.max(...longitudes);

    const pad = 20;
    const width = 800;
    const height = 360;

    const toX = (lng) => {
        const denominator = (maxLng - minLng) || 1;
        return pad + ((lng - minLng) / denominator) * (width - pad * 2);
    };

    const toY = (lat) => {
        const denominator = (maxLat - minLat) || 1;
        return height - pad - ((lat - minLat) / denominator) * (height - pad * 2);
    };

    const routedBinIds = getRoutedBinIdsForDisplayed(routes);

    routes.forEach((route) => {
        const color = route.route_color || '#2563EB';
        const pathPoints = (route.road_path && route.road_path.length) ? route.road_path : (route.waypoints || []);
        const points = pathPoints.map((point) => `${toX(toNumber(point.lng))},${toY(toNumber(point.lat))}`).join(' ');
        if (!points) {
            return;
        }

        const polyline = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
        polyline.setAttribute('points', points);
        polyline.setAttribute('fill', 'none');
        polyline.setAttribute('stroke', color);
        polyline.setAttribute('stroke-width', '3');
        svg.appendChild(polyline);

        (route.waypoints || []).forEach((point) => {
            const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            circle.setAttribute('cx', toX(toNumber(point.lng)));
            circle.setAttribute('cy', toY(toNumber(point.lat)));
            circle.setAttribute('r', '4');
            circle.setAttribute('fill', color);
            svg.appendChild(circle);
        });
    });

    const showBinPoints = document.getElementById('toggle-bin-points')?.checked !== false;
    if (showBinPoints && zoneState.zone?.bins) {
        zoneState.zone.bins.forEach((binItem) => {
            if (!routedBinIds.has(binItem.bin_id)) {
                return;
            }
            const binPoint = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            binPoint.setAttribute('cx', toX(toNumber(binItem.longitude)));
            binPoint.setAttribute('cy', toY(toNumber(binItem.latitude)));
            binPoint.setAttribute('r', '2.5');
            binPoint.setAttribute('fill', '#111827');
            binPoint.setAttribute('opacity', '0.7');
            svg.appendChild(binPoint);
        });
    }

    const showCircleOverlays = document.getElementById('toggle-circle-overlays')?.checked !== false;
    if (showCircleOverlays && zoneState.zone?.bins) {
        const circleOverlayPoints = buildCircleOverlayPoints(routes);
        circleOverlayPoints.forEach((item) => {
            const spread = Math.max(7, Math.min(14, Math.sqrt(item.binsCount) * 1.2));

            const circleOverlay = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            circleOverlay.setAttribute('cx', toX(item.lng));
            circleOverlay.setAttribute('cy', toY(item.lat));
            circleOverlay.setAttribute('r', `${spread}`);
            circleOverlay.setAttribute('fill', 'none');
            circleOverlay.setAttribute('stroke', '#64748b');
            circleOverlay.setAttribute('stroke-width', '1.5');
            circleOverlay.setAttribute('stroke-dasharray', '4 4');
            svg.appendChild(circleOverlay);

            const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
            label.setAttribute('x', toX(item.lng) + spread + 2);
            label.setAttribute('y', toY(item.lat));
            label.setAttribute('font-size', '10');
            label.setAttribute('fill', '#334155');
            label.textContent = item.circleName;
            svg.appendChild(label);
        });
    }
}

function renderMapLegend(routes) {
    const legend = document.getElementById('map-legend');
    if (!legend) {
        return;
    }

    if (!routes || !routes.length) {
        legend.innerHTML = '<strong>Legend:</strong> Run optimization to view vehicle route colors.';
        return;
    }

    const items = routes
        .map((route) => ({ vehicleId: route.vehicle_id, color: route.route_color || '#2563EB' }))
        .filter((item, index, arr) => arr.findIndex((candidate) => candidate.vehicleId === item.vehicleId) === index);

    legend.innerHTML = `
        <strong>Legend:</strong>
        <div class="map-legend-items">
            ${items.map((item) => `
                <span class="map-legend-item">
                    <span class="vehicle-color-dot" style="background:${item.color}"></span>${item.vehicleId}
                </span>
            `).join('')}
        </div>
    `;
}

document.addEventListener('DOMContentLoaded', loadZoneData);

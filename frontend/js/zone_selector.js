async function loadZones() {
    const zoneGrid = document.getElementById('zone-grid');
    const fleetTotal = document.getElementById('city-fleet-total');
    const fleetBreakdown = document.getElementById('fleet-breakdown');
    if (!zoneGrid) {
        return;
    }

    try {
        const response = await fetch('/api/zones/hyderabad');
        const data = await response.json();

        if (!response.ok || data.status !== 'success') {
            throw new Error(data.message || 'Unable to load zone list');
        }

        const zones = data.zones || [];
        if (fleetTotal) {
            fleetTotal.textContent = `Zones: ${data.city_zone_total || 0} | Circles: ${data.city_circle_total || 0} | Fleet: ${data.city_fleet_total || 0} vehicles | Dumper bins: ${data.city_dumper_bins_total || 0}.`;
        }

        const summary = data.fleet_summary;
        if (fleetBreakdown && summary) {
            fleetBreakdown.innerHTML = `
                <strong>Fleet Composition:</strong>
                Heavy: ${summary.heavy_vehicles_total} |
                Medium: ${summary.medium_vehicles_total} |
                Small: ${summary.small_vehicles_total} |
                Additional Support: ${summary.other_support_vehicles}
            `;
        }

        zoneGrid.innerHTML = zones.map((zone) => `
            <article class="zone-card">
                <h3>Zone ${zone.zone_id}: ${zone.zone_name}</h3>
                <p>Circles: ${zone.circles_count || 0}</p>
                <p>Bins: ${zone.bins_count}</p>
                <p>Vehicles: ${zone.vehicles_count}</p>
                <a class="zone-link" href="/zone-${zone.zone_id}">Open Zone Page</a>
            </article>
        `).join('');
    } catch (error) {
        zoneGrid.innerHTML = `<p>${error.message}</p>`;
    }
}

document.addEventListener('DOMContentLoaded', loadZones);

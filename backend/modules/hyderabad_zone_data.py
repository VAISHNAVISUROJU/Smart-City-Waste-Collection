import random
import os
import xml.etree.ElementTree as ET
from copy import deepcopy
from glob import glob
import re


class HyderabadZoneDataManager:
    """Maintains fixed, in-memory data for 5 Hyderabad zones and 18 circles."""

    TOTAL_CITY_VEHICLES = 389
    TOTAL_DUMPER_BINS = 2169
    TOTAL_TRANSFER_STATIONS = 21
    KML_FILENAME = "Bins data.kml"
    DUMPING_YARD = {
        "name": "Jawahar Nagar Dumping Yard",
        "mandal": "Keesara",
        "district": "Ranga Reddy",
        "latitude": 17.5548,
        "longitude": 78.6431,
    }
    FIXED_FLEET_BLUEPRINT = [
        {
            "group": "heavy",
            "type": "25 Ton Tipper",
            "count": 41,
            "carrying_limit_kg": 25000,
            "fuel_efficiency_kml": 3.8,
            "pollution_base": 155.0
        },
        {
            "group": "heavy",
            "type": "10 Ton Tipper",
            "count": 43,
            "carrying_limit_kg": 10000,
            "fuel_efficiency_kml": 4.6,
            "pollution_base": 142.0
        },
        {
            "group": "heavy",
            "type": "Big Compactor",
            "count": 45,
            "carrying_limit_kg": 12000,
            "fuel_efficiency_kml": 4.9,
            "pollution_base": 136.0
        },
        {
            "group": "medium",
            "type": "Dumper Placer",
            "count": 139,
            "carrying_limit_kg": 8000,
            "fuel_efficiency_kml": 5.8,
            "pollution_base": 124.0
        },
        {
            "group": "small",
            "type": "6 Ton Tipper",
            "count": 121,
            "carrying_limit_kg": 6000,
            "fuel_efficiency_kml": 6.6,
            "pollution_base": 116.0
        },
    ]

    ZONE_DEFINITIONS = [
        {
            "name": "East",
            "circles": ["Uppal", "LB Nagar", "Hayathnagar", "Malkajgiri"]
        },
        {
            "name": "South",
            "circles": ["Charminar", "Falaknuma", "Chandrayangutta", "Rajendranagar"]
        },
        {
            "name": "Central",
            "circles": ["Khairatabad", "Amberpet", "Musheerabad", "Himayathnagar"]
        },
        {
            "name": "West",
            "circles": ["Jubilee Hills", "Serilingampally", "Kukatpally"]
        },
        {
            "name": "North",
            "circles": ["Secunderabad", "Alwal", "Quthbullapur"]
        }
    ]

    def __init__(self, config):
        self.city_lat = config.CITY_CENTER_LAT
        self.city_lng = config.CITY_CENTER_LNG
        self.kml_file_path = self._resolve_kml_path()
        self._zones = self._build_fixed_zones()
        self._transfer_stations = self._build_transfer_stations()

    def list_zones(self):
        zones = []
        for zone in self._zones.values():
            zones.append({
                "zone_id": zone["zone_id"],
                "zone_name": zone["zone_name"],
                "circles_count": len(zone["circles"]),
                "bins_count": len(zone["bins"]),
                "vehicles_count": len(zone["vehicles"]),
                "center": zone["center"]
            })
        return zones

    def get_zone_total(self):
        return len(self.ZONE_DEFINITIONS)

    def get_circle_total(self):
        return sum(len(zone["circles"]) for zone in self.ZONE_DEFINITIONS)

    def get_fleet_summary(self):
        """Return city-level fixed fleet composition summary."""
        fixed_total = sum(item["count"] for item in self.FIXED_FLEET_BLUEPRINT)
        support_count = max(0, self.TOTAL_CITY_VEHICLES - fixed_total)

        return {
            "total_city_vehicles": self.TOTAL_CITY_VEHICLES,
            "heavy_vehicles_total": 129,
            "medium_vehicles_total": 139,
            "small_vehicles_total": 121,
            "named_categories_total": fixed_total,
            "other_support_vehicles": support_count,
            "categories": [
                {"type": item["type"], "group": item["group"], "count": item["count"], "carrying_limit_kg": item["carrying_limit_kg"]}
                for item in self.FIXED_FLEET_BLUEPRINT
            ] + ([{
                "type": "Municipal Support Vehicle",
                "group": "support",
                "count": support_count,
                "carrying_limit_kg": 4000
            }] if support_count else [])
        }

    def get_zone(self, zone_id):
        zone = self._zones.get(zone_id)
        return deepcopy(zone) if zone else None

    def simulate_zone_bins(self, zone_id):
        """Regenerate bin quantities/fill levels for a zone (simulation mode)."""
        zone = self._zones.get(zone_id)
        if not zone:
            return None

        for index, bin_item in enumerate(zone["bins"], start=1):
            base = 42 + ((index % 11) * 7) + ((zone_id % 3) * 5)
            random_component = random.randint(0, 35)
            quantity = min(bin_item["capacity_liters"], float(base + random_component))
            bin_item["quantity_kg"] = quantity
            bin_item["fill_level"] = round(min(1.0, quantity / bin_item["capacity_liters"]), 2)

        return self.get_zone(zone_id)

    def get_optimizer_payload(self, zone_id):
        zone = self._zones.get(zone_id)
        if not zone:
            return None

        bins = []
        for bin_item in zone["bins"]:
            bins.append({
                "bin_id": bin_item["bin_id"],
                "latitude": bin_item["latitude"],
                "longitude": bin_item["longitude"],
                "capacity_liters": bin_item["capacity_liters"],
                "fill_level": bin_item["fill_level"],
                "waste_type": bin_item["waste_type"],
                "circle_name": bin_item.get("circle_name"),
                "source": bin_item.get("source"),
                "zone_id": f"ZONE_{zone_id}",
                "priority": "high" if bin_item["fill_level"] >= 0.8 else "medium"
            })

        vehicles = deepcopy(zone["vehicles"])
        return {"bins": bins, "vehicles": vehicles}

    def get_transfer_stations(self, zone_id=None):
        stations = self._transfer_stations
        if zone_id is None:
            return deepcopy(stations)
        return deepcopy([station for station in stations if station.get("zone_id") == zone_id])

    def get_dumping_yard(self):
        return deepcopy(self.DUMPING_YARD)

    def _build_fixed_zones(self):
        zones = {}
        kml_bins_by_zone, kml_circles_by_zone = self._load_bins_from_kml()

        zone_offsets = [
            (-0.025, 0.02),
            (-0.03, -0.02),
            (0.0, 0.0),
            (0.02, -0.03),
            (0.03, 0.03)
        ]

        for index, zone_definition in enumerate(self.ZONE_DEFINITIONS, start=1):
            zone_name = zone_definition["name"]
            bins = kml_bins_by_zone.get(zone_name, [])

            if bins:
                center_lat = round(sum(bin_item["latitude"] for bin_item in bins) / len(bins), 6)
                center_lng = round(sum(bin_item["longitude"] for bin_item in bins) / len(bins), 6)
            else:
                lat_offset, lng_offset = zone_offsets[index - 1]
                center_lat = round(self.city_lat + lat_offset, 6)
                center_lng = round(self.city_lng + lng_offset, 6)
                fallback_count = self.TOTAL_DUMPER_BINS // len(self.ZONE_DEFINITIONS)
                bins = self._build_bins_for_zone(index, center_lat, center_lng, fallback_count)

            circles = sorted(kml_circles_by_zone.get(zone_name, set())) or zone_definition["circles"]
            circles = circles if circles else zone_definition["circles"]

            # Ensure each bin maps to a known circle so UI filters/routes remain valid.
            allowed = {circle.strip().lower() for circle in circles}
            for bin_index, bin_item in enumerate(bins):
                circle_name = str(bin_item.get("circle_name", "")).strip()
                if circle_name and circle_name.lower() in allowed:
                    continue
                bin_item["circle_name"] = circles[bin_index % len(circles)]

            zones[index] = {
                "zone_id": index,
                "zone_name": zone_name,
                "circles": circles,
                "center": {"lat": center_lat, "lng": center_lng},
                "bins": bins,
                "vehicles": []
            }

        self._assign_city_fleet_to_zones(zones)
        return zones

    def _build_bins_for_zone(self, zone_id, center_lat, center_lng, bins_count):
        bins = []
        for i in range(1, bins_count + 1):
            quantity = 50 + ((i % 9) * 8) + (zone_id % 4) * 4
            capacity = 120
            bins.append({
                "bin_id": f"Z{zone_id:02d}_BIN_{i:04d}",
                "latitude": round(center_lat + random.uniform(-0.006, 0.006), 6),
                "longitude": round(center_lng + random.uniform(-0.006, 0.006), 6),
                "capacity_liters": capacity,
                "quantity_kg": float(quantity),
                "fill_level": round(min(1.0, quantity / capacity), 2),
                "waste_type": "dumper"
            })
        return bins

    def _resolve_kml_path(self):
        """Resolve workspace KML path for Hyderabad dumper bins."""
        module_dir = os.path.dirname(os.path.abspath(__file__))
        repo_root = os.path.dirname(os.path.dirname(module_dir))

        # Prefer known filenames first, then fallback to any KML in repo root.
        preferred_names = [
            self.KML_FILENAME,
            "Bins data.kml",
            "bins data.kml",
            "603eb42a-a7c1-48d1-ad94-dec026a46df5 (2).kml",
        ]

        for file_name in preferred_names:
            candidate = os.path.join(repo_root, file_name)
            if os.path.exists(candidate):
                return candidate

        kml_candidates = sorted(glob(os.path.join(repo_root, "*.kml")))
        if kml_candidates:
            # Prefer filenames that look like bin datasets.
            for candidate in kml_candidates:
                file_name = os.path.basename(candidate).lower()
                if "bin" in file_name:
                    return candidate
            return kml_candidates[0]

        # Keep deterministic fallback even if file is missing.
        return os.path.join(repo_root, self.KML_FILENAME)

    def _load_bins_from_kml(self):
        """Load bins grouped by zone and circles from KML file."""
        bins_by_zone = {zone["name"]: [] for zone in self.ZONE_DEFINITIONS}
        circles_by_zone = {zone["name"]: set() for zone in self.ZONE_DEFINITIONS}

        if not os.path.exists(self.kml_file_path):
            return bins_by_zone, circles_by_zone

        try:
            namespace = {'kml': 'http://www.opengis.net/kml/2.2'}
            tree = ET.parse(self.kml_file_path)
            root = tree.getroot()
            placemarks = root.findall('.//kml:Placemark', namespace)

            bin_counter = 1
            for placemark in placemarks:
                data_map = {}
                for simple_data in placemark.findall('.//kml:SimpleData', namespace):
                    key = simple_data.attrib.get('name', '').strip()
                    value = (simple_data.text or '').strip()
                    data_map[key] = value

                zone_name = self._normalize_zone_name(data_map.get('Zone', ''))
                if zone_name not in bins_by_zone:
                    continue

                latitude, longitude = self._extract_coordinates(placemark, data_map, namespace)
                if latitude is None or longitude is None:
                    continue

                circle_name = self._normalize_circle_name(data_map.get('Circleno_Name', ''))
                if circle_name:
                    circles_by_zone[zone_name].add(circle_name)

                capacity = 120
                quantity = float(45 + (bin_counter % 10) * 7)
                bins_by_zone[zone_name].append({
                    'bin_id': f'KML_BIN_{bin_counter:05d}',
                    'latitude': round(latitude, 6),
                    'longitude': round(longitude, 6),
                    'capacity_liters': capacity,
                    'quantity_kg': quantity,
                    'fill_level': round(min(1.0, quantity / capacity), 2),
                    'waste_type': 'dumper',
                    'ward_name': data_map.get('Wardno_Name', ''),
                    'circle_name': circle_name,
                    'address': data_map.get('Assessor_Address', ''),
                    'source': 'hyderabad_kml'
                })
                bin_counter += 1

            return bins_by_zone, circles_by_zone
        except Exception:
            return bins_by_zone, circles_by_zone

    def _normalize_zone_name(self, zone_text):
        raw = re.sub(r'\s+', ' ', (zone_text or '').strip()).upper()
        mapping = {
            'EAST': 'East',
            'SOUTH': 'South',
            'CENTRAL': 'Central',
            'WEST': 'West',
            'NORTH': 'North'
        }

        for token, normalized in mapping.items():
            if token in raw:
                return normalized
        return ''

    def _normalize_circle_name(self, circle_text):
        raw = re.sub(r'\s+', ' ', (circle_text or '').strip())
        if not raw:
            return ''

        # Handle values like "13-LB Nagar" or "Circle-13 LB Nagar".
        cleaned = raw
        if '-' in cleaned:
            cleaned = cleaned.split('-', 1)[1].strip()
        cleaned = re.sub(r'^(?:circle|circleno|circle\s*no)\s*[-:]?\s*\d*\s*', '', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'^\d+\s*[-:]?\s*', '', cleaned).strip()

        if not cleaned:
            cleaned = raw

        canonical = {
            circle.lower(): circle
            for zone in self.ZONE_DEFINITIONS
            for circle in zone.get('circles', [])
        }

        lowered = cleaned.lower()
        if lowered in canonical:
            return canonical[lowered]

        for key, value in canonical.items():
            if lowered.endswith(key):
                return value

        # Fallback: preserve acronyms better than str.title().
        tokens = [token.upper() if len(token) <= 2 else token.capitalize() for token in cleaned.split(' ')]
        return ' '.join(tokens)

    def _extract_coordinates(self, placemark, data_map, namespace):
        try:
            latitude = float(data_map.get('Latitude', '')) if data_map.get('Latitude') else None
            longitude = float(data_map.get('Longitude', '')) if data_map.get('Longitude') else None
            if latitude is not None and longitude is not None:
                return latitude, longitude
        except Exception:
            pass

        coordinates = placemark.find('.//kml:coordinates', namespace)
        if coordinates is not None and coordinates.text:
            parts = coordinates.text.strip().split(',')
            if len(parts) >= 2:
                try:
                    return float(parts[1]), float(parts[0])
                except Exception:
                    return None, None
        return None, None

    def _assign_city_fleet_to_zones(self, zones):
        zone_ids = sorted(zones.keys())
        vehicle_sequence = 1

        fixed_total = 0
        for spec in self.FIXED_FLEET_BLUEPRINT:
            fixed_total += spec["count"]
            vehicle_sequence = self._add_vehicles_from_spec(zones, zone_ids, spec, vehicle_sequence)

        remaining_support = max(0, self.TOTAL_CITY_VEHICLES - fixed_total)
        if remaining_support:
            support_spec = {
                "group": "support",
                "type": "Municipal Support Vehicle",
                "count": remaining_support,
                "carrying_limit_kg": 4000,
                "fuel_efficiency_kml": 7.0,
                "pollution_base": 118.0
            }
            self._add_vehicles_from_spec(zones, zone_ids, support_spec, vehicle_sequence)

    def _add_vehicles_from_spec(self, zones, zone_ids, spec, start_sequence):
        sequence = start_sequence

        for _ in range(spec["count"]):
            zone_id = zone_ids[(sequence - 1) % len(zone_ids)]
            zone = zones[zone_id]
            local_idx = len(zone["vehicles"]) + 1

            center_lat = zone["center"]["lat"]
            center_lng = zone["center"]["lng"]

            vehicle = {
                "vehicle_id": f"VEH_{sequence:05d}",
                "type": spec["type"],
                "fleet_group": spec["group"],
                "carrying_limit_kg": spec["carrying_limit_kg"],
                "capacity_liters": spec["carrying_limit_kg"],
                "fuel_efficiency_kml": spec["fuel_efficiency_kml"],
                "current_fuel_liters": 50.0,
                "pollution_level": round(spec["pollution_base"] + (zone_id * 1.2) + ((local_idx % 9) * 0.9), 2),
                "status": "available",
                "current_lat": round(center_lat + ((local_idx % 25) * 0.00025), 6),
                "current_lng": round(center_lng - ((local_idx % 25) * 0.00025), 6),
                "health_score": max(70, 94 - (local_idx % 20)),
                "color": self._color_from_index(sequence),
                "assigned_zone": f"ZONE_{zone_id}"
            }

            zone["vehicles"].append(vehicle)
            sequence += 1

        return sequence

    def _build_transfer_stations(self):
        """Build 21 transfer stations distributed across city circles/zones."""
        circle_entries = []
        for zone_id, zone in self._zones.items():
            circle_bins = {}
            for bin_item in zone.get("bins", []):
                circle_name = bin_item.get("circle_name") or "Unknown Circle"
                if circle_name not in circle_bins:
                    circle_bins[circle_name] = []
                circle_bins[circle_name].append(bin_item)

            if not circle_bins:
                circle_entries.append({
                    "zone_id": zone_id,
                    "zone_name": zone.get("zone_name"),
                    "circle_name": f"{zone.get('zone_name')} Circle",
                    "latitude": zone["center"]["lat"],
                    "longitude": zone["center"]["lng"],
                    "bin_count": 0,
                })
                continue

            for circle_name, bins in circle_bins.items():
                avg_lat = sum(item["latitude"] for item in bins) / len(bins)
                avg_lng = sum(item["longitude"] for item in bins) / len(bins)
                circle_entries.append({
                    "zone_id": zone_id,
                    "zone_name": zone.get("zone_name"),
                    "circle_name": circle_name,
                    "latitude": round(avg_lat, 6),
                    "longitude": round(avg_lng, 6),
                    "bin_count": len(bins),
                })

        # Base: one station per available circle entry.
        stations = []
        station_seq = 1
        for entry in circle_entries:
            stations.append({
                "station_id": f"TS_{station_seq:02d}",
                "name": f"Transfer Station {station_seq}",
                "zone_id": entry["zone_id"],
                "zone_name": entry["zone_name"],
                "circle_name": entry["circle_name"],
                "latitude": entry["latitude"],
                "longitude": entry["longitude"],
            })
            station_seq += 1

        # Add extra stations to reach exactly 21 based on densest circles.
        if len(stations) < self.TOTAL_TRANSFER_STATIONS:
            densest = sorted(circle_entries, key=lambda item: item.get("bin_count", 0), reverse=True)
            idx = 0
            while len(stations) < self.TOTAL_TRANSFER_STATIONS and densest:
                base = densest[idx % len(densest)]
                extra_index = len(stations) + 1
                latitude = round(base["latitude"] + ((extra_index % 3) - 1) * 0.0022, 6)
                longitude = round(base["longitude"] + ((extra_index % 2) * 2 - 1) * 0.0022, 6)
                stations.append({
                    "station_id": f"TS_{station_seq:02d}",
                    "name": f"Transfer Station {station_seq}",
                    "zone_id": base["zone_id"],
                    "zone_name": base["zone_name"],
                    "circle_name": base["circle_name"],
                    "latitude": latitude,
                    "longitude": longitude,
                })
                station_seq += 1
                idx += 1

        return stations[:self.TOTAL_TRANSFER_STATIONS]

    def _color_from_index(self, index):
        """Generate stable, visually distinct color from vehicle index."""
        hue = (index * 137) % 360
        return f"hsl({hue}, 75%, 45%)"

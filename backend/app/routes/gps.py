from flask import Blueprint, request, jsonify, current_app
from datetime import datetime

from app.services.gps_service import GPSService

gps = Blueprint('gps', __name__)


@gps.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'gps_service'
    })


@gps.route('/region', methods=['GET'])
def get_region_by_coords():
    try:
        latitude = request.args.get('latitude', type=float)
        longitude = request.args.get('longitude', type=float)

        if latitude is None or longitude is None:
            return jsonify({'error': 'Latitude and longitude are required'}), 400

        gps_service = GPSService()
        gps_service.load_regions(current_app.config['GPS_DATA_PATH'])

        region = gps_service.find_region(latitude, longitude)
        
        if not region:
            return jsonify({'error': 'Region not found'}), 404

        return jsonify(region)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gps.route('/location', methods=['GET'])
def get_location_info():
    try:
        latitude = request.args.get('latitude', type=float)
        longitude = request.args.get('longitude', type=float)

        if latitude is None or longitude is None:
            return jsonify({'error': 'Latitude and longitude are required'}), 400

        gps_service = GPSService()
        gps_service.load_regions(current_app.config['GPS_DATA_PATH'])

        location = gps_service.get_location_by_coords(latitude, longitude)
        region = gps_service.find_region(latitude, longitude)
        common_diseases = gps_service.get_common_diseases_by_location(latitude, longitude)

        result = {
            'coordinates': {
                'latitude': latitude,
                'longitude': longitude
            },
            'reverse_geocoding': location,
            'region': region,
            'common_diseases_info': common_diseases
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gps.route('/common-diseases', methods=['GET'])
def get_common_diseases():
    try:
        latitude = request.args.get('latitude', type=float)
        longitude = request.args.get('longitude', type=float)
        region_name = request.args.get('region_name')

        gps_service = GPSService()
        gps_service.load_regions(current_app.config['GPS_DATA_PATH'])

        if latitude is not None and longitude is not None:
            result = gps_service.get_common_diseases_by_location(latitude, longitude)
        elif region_name:
            regions = gps_service._regions if gps_service._regions else gps_service.load_regions(
                current_app.config['GPS_DATA_PATH']
            )
            result = None
            for region in regions:
                if region_name.lower() in region.get('name', '').lower():
                    result = {
                        'region': region.get('name'),
                        'common_diseases': region.get('common_diseases', []),
                        'climate_zone': region.get('climate_zone'),
                        'soil_type': region.get('soil_type')
                    }
                    break
        else:
            regions = gps_service._regions if gps_service._regions else gps_service.load_regions(
                current_app.config['GPS_DATA_PATH']
            )
            return jsonify({
                'message': 'Provide coordinates or region_name for specific region',
                'all_regions': [
                    {
                        'name': r.get('name'),
                        'common_diseases': r.get('common_diseases', [])
                    } for r in regions
                ]
            })

        if not result:
            return jsonify({'error': 'Region not found'}), 404

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gps.route('/nearby-diagnoses', methods=['GET'])
def get_nearby_diagnoses():
    try:
        latitude = request.args.get('latitude', type=float)
        longitude = request.args.get('longitude', type=float)
        radius_km = request.args.get('radius_km', 50, type=float)
        limit = request.args.get('limit', 10, type=int)

        if latitude is None or longitude is None:
            return jsonify({'error': 'Latitude and longitude are required'}), 400

        gps_service = GPSService()
        gps_service.load_regions(current_app.config['GPS_DATA_PATH'])

        nearby_diagnoses = gps_service.get_nearby_diagnoses(
            latitude, longitude, radius_km=radius_km, limit=limit
        )

        return jsonify({
            'center': {
                'latitude': latitude,
                'longitude': longitude
            },
            'radius_km': radius_km,
            'nearby_diagnoses_count': len(nearby_diagnoses),
            'nearby_diagnoses': nearby_diagnoses
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gps.route('/regions', methods=['GET'])
def get_all_regions():
    try:
        gps_service = GPSService()
        regions = gps_service.load_regions(current_app.config['GPS_DATA_PATH'])

        return jsonify({
            'count': len(regions),
            'regions': regions
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

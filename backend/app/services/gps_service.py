import os
import json
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable

from app import db
from app.models import Region


class GPSService:
    _instance = None
    _regions = None
    _geolocator = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._geolocator is None:
            self._geolocator = Nominatim(user_agent="chongzi_pest_detection")

    def load_regions(self, gps_data_path):
        if self._regions is None:
            if os.path.exists(gps_data_path):
                with open(gps_data_path, 'r', encoding='utf-8') as f:
                    self._regions = json.load(f)
            else:
                self._regions = self._get_default_regions()
                os.makedirs(os.path.dirname(gps_data_path), exist_ok=True)
                with open(gps_data_path, 'w', encoding='utf-8') as f:
                    json.dump(self._regions, f, ensure_ascii=False, indent=2)
        
        return self._regions

    def _get_default_regions(self):
        return [
            {
                "name": "东北地区",
                "province": "黑龙江,吉林,辽宁",
                "city": "",
                "district": "",
                "latitude_min": 38.0,
                "latitude_max": 54.0,
                "longitude_min": 118.0,
                "longitude_max": 135.0,
                "common_diseases": [
                    "玉米大斑病", "玉米小斑病", "水稻稻瘟病", "大豆灰斑病", "马铃薯晚疫病"
                ],
                "climate_zone": "温带季风气候",
                "soil_type": "黑土,黑钙土"
            },
            {
                "name": "华北地区",
                "province": "北京,天津,河北,山西,内蒙古",
                "city": "",
                "district": "",
                "latitude_min": 34.0,
                "latitude_max": 42.0,
                "longitude_min": 110.0,
                "longitude_max": 120.0,
                "common_diseases": [
                    "小麦条锈病", "小麦白粉病", "玉米粗缩病", "苹果腐烂病", "番茄早疫病"
                ],
                "climate_zone": "温带大陆性季风气候",
                "soil_type": "褐土,潮土"
            },
            {
                "name": "华东地区",
                "province": "上海,江苏,浙江,安徽,福建,江西,山东",
                "city": "",
                "district": "",
                "latitude_min": 24.0,
                "latitude_max": 38.0,
                "longitude_min": 116.0,
                "longitude_max": 123.0,
                "common_diseases": [
                    "水稻纹枯病", "水稻稻曲病", "小麦赤霉病", "油菜菌核病", "柑橘黄龙病"
                ],
                "climate_zone": "亚热带季风气候",
                "soil_type": "红壤,黄壤,水稻土"
            },
            {
                "name": "华中地区",
                "province": "河南,湖北,湖南",
                "city": "",
                "district": "",
                "latitude_min": 24.0,
                "latitude_max": 35.0,
                "longitude_min": 108.0,
                "longitude_max": 114.0,
                "common_diseases": [
                    "水稻稻瘟病", "棉花枯萎病", "油菜菌核病", "茶炭疽病", "烟草黑胫病"
                ],
                "climate_zone": "亚热带季风气候",
                "soil_type": "红壤,黄棕壤,水稻土"
            },
            {
                "name": "华南地区",
                "province": "广东,广西,海南,香港,澳门",
                "city": "",
                "district": "",
                "latitude_min": 18.0,
                "latitude_max": 26.0,
                "longitude_min": 108.0,
                "longitude_max": 117.0,
                "common_diseases": [
                    "香蕉枯萎病", "柑橘溃疡病", "荔枝霜疫霉病", "芒果炭疽病", "水稻细菌性条斑病"
                ],
                "climate_zone": "热带,亚热带季风气候",
                "soil_type": "砖红壤,赤红壤"
            },
            {
                "name": "西南地区",
                "province": "四川,贵州,云南,重庆,西藏",
                "city": "",
                "district": "",
                "latitude_min": 21.0,
                "latitude_max": 34.0,
                "longitude_min": 97.0,
                "longitude_max": 110.0,
                "common_diseases": [
                    "马铃薯晚疫病", "烟草赤星病", "玉米纹枯病", "小麦锈病", "水稻稻瘟病"
                ],
                "climate_zone": "亚热带高原季风气候",
                "soil_type": "紫色土,红壤,黄壤"
            },
            {
                "name": "西北地区",
                "province": "陕西,甘肃,青海,宁夏,新疆",
                "city": "",
                "district": "",
                "latitude_min": 32.0,
                "latitude_max": 49.0,
                "longitude_min": 73.0,
                "longitude_max": 109.0,
                "common_diseases": [
                    "小麦条锈病", "玉米丝黑穗病", "棉花黄萎病", "葡萄霜霉病", "苹果褐斑病"
                ],
                "climate_zone": "温带大陆性气候",
                "soil_type": "绿洲土,灌淤土,漠土"
            }
        ]

    def get_location_by_coords(self, latitude, longitude):
        try:
            location = self._geolocator.reverse((latitude, longitude), exactly_one=True, language='zh-CN')
            if location:
                address = location.raw.get('address', {})
                return {
                    'formatted_address': location.address,
                    'province': address.get('state', ''),
                    'city': address.get('city', ''),
                    'district': address.get('county', ''),
                    'town': address.get('town', ''),
                    'village': address.get('village', '')
                }
            return None
        except (GeocoderTimedOut, GeocoderUnavailable) as e:
            print(f"Geocoding error: {e}")
            return None

    def find_region(self, latitude, longitude):
        if self._regions is None:
            return None

        for region in self._regions:
            lat_min = region.get('latitude_min', -90)
            lat_max = region.get('latitude_max', 90)
            lon_min = region.get('longitude_min', -180)
            lon_max = region.get('longitude_max', 180)

            if (lat_min <= latitude <= lat_max and 
                lon_min <= longitude <= lon_max):
                return region

        return self._find_nearest_region(latitude, longitude)

    def _find_nearest_region(self, latitude, longitude):
        if not self._regions:
            return None

        nearest = None
        min_distance = float('inf')
        point = (latitude, longitude)

        for region in self._regions:
            center_lat = (region.get('latitude_min', 0) + region.get('latitude_max', 0)) / 2
            center_lon = (region.get('longitude_min', 0) + region.get('longitude_max', 0)) / 2
            center = (center_lat, center_lon)
            
            distance = geodesic(point, center).kilometers
            if distance < min_distance:
                min_distance = distance
                nearest = region

        return nearest

    def get_common_diseases_by_location(self, latitude, longitude):
        region = self.find_region(latitude, longitude)
        if region:
            return {
                'region': region.get('name', ''),
                'common_diseases': region.get('common_diseases', []),
                'climate_zone': region.get('climate_zone', ''),
                'soil_type': region.get('soil_type', '')
            }
        return None

    def get_nearby_diagnoses(self, latitude, longitude, radius_km=50, limit=10):
        from app.models import Diagnosis
        from datetime import datetime, timedelta

        diagnoses = Diagnosis.query.filter(
            Diagnosis.latitude.isnot(None),
            Diagnosis.longitude.isnot(None),
            Diagnosis.created_at >= datetime.utcnow() - timedelta(days=30)
        ).all()

        nearby_diagnoses = []
        point = (latitude, longitude)

        for diag in diagnoses:
            diag_point = (diag.latitude, diag.longitude)
            distance = geodesic(point, diag_point).kilometers
            
            if distance <= radius_km:
                nearby_diagnoses.append({
                    'diagnosis': diag.to_dict(),
                    'distance_km': round(distance, 2)
                })

        nearby_diagnoses.sort(key=lambda x: x['distance_km'])
        return nearby_diagnoses[:limit]

import os
import sys

from flask import jsonify
from flask_migrate import Migrate

from app import create_app, db
from app.models import User, Disease, Diagnosis, Pesticide, Region

app = create_app(os.getenv('FLASK_ENV') or 'default')
migrate = Migrate(app, db)


@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Disease': Disease,
        'Diagnosis': Diagnosis,
        'Pesticide': Pesticide,
        'Region': Region
    }


@app.cli.command()
def init_db():
    db.create_all()
    print('Database initialized!')


@app.cli.command()
def seed_data():
    from app.services.pesticide_recommendation import PesticideRecommendationService
    from app.services.gps_service import GPSService
    
    pesticide_service = PesticideRecommendationService()
    pesticides = pesticide_service._get_default_pesticides()
    
    for p in pesticides:
        existing = Pesticide.query.filter_by(name=p['name']).first()
        if not existing:
            import json
            new_p = Pesticide(
                name=p['name'],
                brand=p.get('brand'),
                active_ingredient=p.get('active_ingredient'),
                concentration=p.get('concentration'),
                category=p.get('category'),
                target_diseases=json.dumps(p.get('target_diseases', [])) if p.get('target_diseases') else None,
                usage_method=p.get('usage_method'),
                dosage=p.get('dosage'),
                safety_interval=p.get('safety_interval'),
                precautions=json.dumps(p.get('precautions', [])) if p.get('precautions') else None
            )
            db.session.add(new_p)
    
    gps_service = GPSService()
    regions = gps_service._get_default_regions()
    
    for r in regions:
        existing = Region.query.filter_by(name=r['name']).first()
        if not existing:
            import json
            new_r = Region(
                name=r['name'],
                province=r.get('province'),
                city=r.get('city'),
                district=r.get('district'),
                latitude_min=r.get('latitude_min'),
                latitude_max=r.get('latitude_max'),
                longitude_min=r.get('longitude_min'),
                longitude_max=r.get('longitude_max'),
                common_diseases=json.dumps(r.get('common_diseases', [])) if r.get('common_diseases') else None,
                climate_zone=r.get('climate_zone'),
                soil_type=r.get('soil_type')
            )
            db.session.add(new_r)
    
    db.session.commit()
    print('Sample data seeded successfully!')


@app.route('/')
def index():
    return jsonify({
        'name': 'Chongzi Pest Detection API',
        'version': '1.0.0',
        'status': 'running',
        'endpoints': {
            'diagnosis': '/api/diagnosis',
            'gps': '/api/gps',
            'model': '/api/model',
            'pesticide': '/api/pesticide',
            'sync': '/api/sync'
        }
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

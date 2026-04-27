from datetime import datetime
from app import db


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    diagnoses = db.relationship('Diagnosis', backref='user', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat()
        }


class Disease(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    scientific_name = db.Column(db.String(150))
    category = db.Column(db.String(50))
    description = db.Column(db.Text)
    symptoms = db.Column(db.Text)
    causes = db.Column(db.Text)
    plant_type = db.Column(db.String(50))
    label_index = db.Column(db.Integer, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'scientific_name': self.scientific_name,
            'category': self.category,
            'description': self.description,
            'symptoms': self.symptoms,
            'causes': self.causes,
            'plant_type': self.plant_type,
            'label_index': self.label_index
        }


class Diagnosis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    image_path = db.Column(db.String(500))
    disease_id = db.Column(db.Integer, db.ForeignKey('disease.id'), nullable=True)
    disease_name = db.Column(db.String(100))
    confidence = db.Column(db.Float)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    location_name = db.Column(db.String(200))
    is_offline = db.Column(db.Boolean, default=False)
    cloud_review_status = db.Column(db.String(20), default='pending')
    cloud_review_comment = db.Column(db.Text)
    pesticide_recommendation = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    synced_at = db.Column(db.DateTime)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'image_path': self.image_path,
            'disease_id': self.disease_id,
            'disease_name': self.disease_name,
            'confidence': self.confidence,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'location_name': self.location_name,
            'is_offline': self.is_offline,
            'cloud_review_status': self.cloud_review_status,
            'cloud_review_comment': self.cloud_review_comment,
            'pesticide_recommendation': self.pesticide_recommendation,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'synced_at': self.synced_at.isoformat() if self.synced_at else None
        }


class Pesticide(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    brand = db.Column(db.String(100))
    active_ingredient = db.Column(db.String(200))
    concentration = db.Column(db.String(50))
    category = db.Column(db.String(50))
    target_diseases = db.Column(db.Text)
    usage_method = db.Column(db.Text)
    dosage = db.Column(db.String(200))
    safety_interval = db.Column(db.String(100))
    precautions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'brand': self.brand,
            'active_ingredient': self.active_ingredient,
            'concentration': self.concentration,
            'category': self.category,
            'target_diseases': self.target_diseases,
            'usage_method': self.usage_method,
            'dosage': self.dosage,
            'safety_interval': self.safety_interval,
            'precautions': self.precautions
        }


class Region(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    province = db.Column(db.String(50))
    city = db.Column(db.String(50))
    district = db.Column(db.String(50))
    latitude_min = db.Column(db.Float)
    latitude_max = db.Column(db.Float)
    longitude_min = db.Column(db.Float)
    longitude_max = db.Column(db.Float)
    common_diseases = db.Column(db.Text)
    climate_zone = db.Column(db.String(50))
    soil_type = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'province': self.province,
            'city': self.city,
            'district': self.district,
            'latitude_min': self.latitude_min,
            'latitude_max': self.latitude_max,
            'longitude_min': self.longitude_min,
            'longitude_max': self.longitude_max,
            'common_diseases': self.common_diseases,
            'climate_zone': self.climate_zone,
            'soil_type': self.soil_type
        }

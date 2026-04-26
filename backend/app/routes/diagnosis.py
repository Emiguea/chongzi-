from flask import Blueprint, request, jsonify, current_app
import os
import uuid
from datetime import datetime

from app import db
from app.models import Diagnosis, Disease
from app.services.inference import ModelInferenceService
from app.services.gps_service import GPSService
from app.services.pesticide_recommendation import PesticideRecommendationService
from app.services.image_processing import ImageProcessor

diagnosis = Blueprint('diagnosis', __name__)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


@diagnosis.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'diagnosis_service'
    })


@diagnosis.route('/identify', methods=['POST'])
def identify_disease():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed'}), 400
        
        use_enhancement = request.form.get('use_enhancement', 'false').lower() == 'true'
        
        user_id = request.form.get('user_id')
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        notes = request.form.get('notes', '')
        is_offline = request.form.get('is_offline', 'false').lower() == 'true'

        upload_dir = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_dir, exist_ok=True)
        
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        image_path = os.path.join(upload_dir, unique_filename)
        file.save(image_path)

        inference_service = ModelInferenceService()
        model, labels = inference_service.load_model(
            current_app.config['MODEL_PATH'],
            current_app.config['MODEL_LABELS_PATH']
        )

        image_tensor = inference_service.preprocess_image(image_path, use_enhancement)
        
        if image_tensor is None:
            return jsonify({'error': 'Failed to preprocess image'}), 500

        predictions, error = inference_service.predict(image_tensor, top_k=5)
        
        if error:
            return jsonify({'error': error}), 500

        top_prediction = predictions[0] if predictions else None
        
        confidence_threshold = current_app.config['CONFIDENCE_THRESHOLD']
        
        location_name = None
        region_info = None
        if latitude and longitude:
            gps_service = GPSService()
            gps_service.load_regions(current_app.config['GPS_DATA_PATH'])
            
            location = gps_service.get_location_by_coords(latitude, longitude)
            if location:
                location_name = location.get('formatted_address', '')
            
            region_info = gps_service.get_common_diseases_by_location(latitude, longitude)

        pesticide_recommendation = None
        if top_prediction and top_prediction['confidence'] >= confidence_threshold:
            disease_name = top_prediction['disease_name']
            
            processor = ImageProcessor()
            segmentation_info, _ = processor.segment_disease_region(image_path)
            severity = segmentation_info.get('severity') if segmentation_info else None
            
            pesticide_service = PesticideRecommendationService()
            pesticide_service.load_pesticides(current_app.config['PESTICIDES_DATA_PATH'])
            
            pesticide_recommendation = pesticide_service.recommend_for_disease(
                disease_name,
                severity=severity
            )

        diagnosis_record = Diagnosis(
            user_id=user_id,
            image_path=image_path,
            disease_name=top_prediction['disease_name'] if top_prediction else None,
            confidence=top_prediction['confidence'] if top_prediction else None,
            latitude=latitude,
            longitude=longitude,
            location_name=location_name,
            is_offline=is_offline,
            pesticide_recommendation=str(pesticide_recommendation) if pesticide_recommendation else None,
            notes=notes
        )
        
        db.session.add(diagnosis_record)
        db.session.commit()

        result = {
            'diagnosis_id': diagnosis_record.id,
            'timestamp': datetime.utcnow().isoformat(),
            'confidence_threshold': confidence_threshold,
            'top_prediction': top_prediction,
            'all_predictions': predictions,
            'location': {
                'latitude': latitude,
                'longitude': longitude,
                'name': location_name,
                'region_info': region_info
            } if latitude and longitude else None,
            'pesticide_recommendation': pesticide_recommendation,
            'is_offline': is_offline
        }

        return jsonify(result)

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@diagnosis.route('/history', methods=['GET'])
def get_diagnosis_history():
    try:
        user_id = request.args.get('user_id')
        limit = request.args.get('limit', 20, type=int)
        offset = request.args.get('offset', 0, type=int)

        query = Diagnosis.query
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        total_count = query.count()
        diagnoses = query.order_by(Diagnosis.created_at.desc()).offset(offset).limit(limit).all()

        return jsonify({
            'total_count': total_count,
            'limit': limit,
            'offset': offset,
            'diagnoses': [d.to_dict() for d in diagnoses]
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@diagnosis.route('/<int:diagnosis_id>', methods=['GET'])
def get_diagnosis(diagnosis_id):
    try:
        diagnosis = Diagnosis.query.get_or_404(diagnosis_id)
        return jsonify(diagnosis.to_dict())

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@diagnosis.route('/<int:diagnosis_id>/review', methods=['POST'])
def update_cloud_review(diagnosis_id):
    try:
        diagnosis = Diagnosis.query.get_or_404(diagnosis_id)
        
        status = request.json.get('status')
        comment = request.json.get('comment', '')
        
        if status not in ['approved', 'rejected', 'pending']:
            return jsonify({'error': 'Invalid review status'}), 400
        
        diagnosis.cloud_review_status = status
        diagnosis.cloud_review_comment = comment
        
        db.session.commit()
        
        return jsonify(diagnosis.to_dict())

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@diagnosis.route('/stats', methods=['GET'])
def get_diagnosis_stats():
    try:
        user_id = request.args.get('user_id')
        
        query = Diagnosis.query
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        total_count = query.count()
        offline_count = query.filter_by(is_offline=True).count()
        
        from sqlalchemy import func
        disease_stats = db.session.query(
            Diagnosis.disease_name,
            func.count(Diagnosis.id).label('count')
        )
        if user_id:
            disease_stats = disease_stats.filter_by(user_id=user_id)
        disease_stats = disease_stats.group_by(Diagnosis.disease_name).order_by(
            func.count(Diagnosis.id).desc()
        ).limit(10).all()

        return jsonify({
            'total_diagnoses': total_count,
            'offline_diagnoses': offline_count,
            'online_diagnoses': total_count - offline_count,
            'top_diseases': [{'name': ds[0], 'count': ds[1]} for ds in disease_stats if ds[0]]
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

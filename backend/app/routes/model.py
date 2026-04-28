from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
import os

from app.services.inference import ModelInferenceService
from app.services.image_processing import ImageProcessor

model = Blueprint('model', __name__)


@model.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'model_service'
    })


@model.route('/info', methods=['GET'])
def get_model_info():
    try:
        inference_service = ModelInferenceService()
        model, labels = inference_service.load_model(
            current_app.config['MODEL_PATH'],
            current_app.config['MODEL_LABELS_PATH']
        )

        model_path = current_app.config['MODEL_PATH']
        model_exists = os.path.exists(model_path)
        model_size = os.path.getsize(model_path) if model_exists else 0

        return jsonify({
            'model_type': 'ResNet50',
            'model_path': model_path,
            'model_exists': model_exists,
            'model_size_bytes': model_size,
            'model_size_mb': round(model_size / (1024 * 1024), 2) if model_exists else 0,
            'num_classes': len(labels),
            'labels': labels,
            'confidence_threshold': current_app.config['CONFIDENCE_THRESHOLD'],
            'offline_mode': current_app.config['OFFLINE_MODE']
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@model.route('/labels', methods=['GET'])
def get_labels():
    try:
        inference_service = ModelInferenceService()
        model, labels = inference_service.load_model(
            current_app.config['MODEL_PATH'],
            current_app.config['MODEL_LABELS_PATH']
        )

        return jsonify({
            'count': len(labels),
            'labels': labels
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@model.route('/predict', methods=['POST'])
def predict():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400

        top_k = request.form.get('top_k', 5, type=int)
        use_enhancement = request.form.get('use_enhancement', 'false').lower() == 'true'

        upload_dir = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_dir, exist_ok=True)
        
        import uuid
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

        predictions, error = inference_service.predict(image_tensor, top_k=top_k)
        
        if error:
            return jsonify({'error': error}), 500

        confidence_threshold = current_app.config['CONFIDENCE_THRESHOLD']
        
        top_prediction = predictions[0] if predictions else None
        is_confident = top_prediction and top_prediction['confidence'] >= confidence_threshold

        return jsonify({
            'timestamp': datetime.utcnow().isoformat(),
            'confidence_threshold': confidence_threshold,
            'is_confident': is_confident,
            'top_prediction': top_prediction,
            'predictions': predictions
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@model.route('/enhance', methods=['POST'])
def enhance_image():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400

        upload_dir = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_dir, exist_ok=True)
        
        import uuid
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        image_path = os.path.join(upload_dir, unique_filename)
        file.save(image_path)

        processor = ImageProcessor()
        
        enhanced_path = processor.enhance_image(image_path)
        
        segmentation_info, _ = processor.segment_disease_region(image_path)

        result = {
            'original_path': image_path,
            'enhanced_path': enhanced_path,
            'segmentation': segmentation_info,
            'timestamp': datetime.utcnow().isoformat()
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@model.route('/preprocess', methods=['POST'])
def preprocess_image():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400

        operation = request.form.get('operation', 'all')
        target_size = request.form.get('target_size', '224,224')
        try:
            target_size = tuple(map(int, target_size.split(',')))
        except:
            target_size = (224, 224)

        upload_dir = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_dir, exist_ok=True)
        
        import uuid
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        image_path = os.path.join(upload_dir, unique_filename)
        file.save(image_path)

        processor = ImageProcessor()
        
        results = {}

        if operation in ['all', 'enhance']:
            results['enhanced'] = processor.enhance_image(image_path)

        if operation in ['all', 'resize']:
            results['resized'] = processor.resize_for_model(image_path, target_size)

        if operation in ['all', 'normalize']:
            results['normalized'] = processor.normalize_image(image_path)

        if operation in ['all', 'segment']:
            segmentation_info, _ = processor.segment_disease_region(image_path)
            results['segmentation'] = segmentation_info

        if operation in ['all', 'edges']:
            results['edges'] = processor.detect_edges(image_path)

        return jsonify({
            'original_path': image_path,
            'operations': results,
            'timestamp': datetime.utcnow().isoformat()
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

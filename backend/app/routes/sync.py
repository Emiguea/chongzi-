from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
import json

from app import db
from app.models import Diagnosis

sync = Blueprint('sync', __name__)


@sync.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'sync_service'
    })


@sync.route('/upload', methods=['POST'])
def upload_offline_diagnoses():
    try:
        data = request.get_json()
        
        if not data or 'diagnoses' not in data:
            return jsonify({'error': 'No diagnoses data provided'}), 400

        diagnoses = data['diagnoses']
        user_id = data.get('user_id')
        device_id = data.get('device_id')

        if not isinstance(diagnoses, list):
            return jsonify({'error': 'diagnoses must be a list'}), 400

        results = {
            'success': [],
            'failed': [],
            'skipped': []
        }

        for diag_data in diagnoses:
            try:
                offline_id = diag_data.get('id') or diag_data.get('offline_id')
                
                existing = Diagnosis.query.filter(
                    (Diagnosis.image_path == diag_data.get('image_path')) &
                    (Diagnosis.created_at == diag_data.get('created_at'))
                ).first() if diag_data.get('image_path') else None

                if existing:
                    results['skipped'].append({
                        'offline_id': offline_id,
                        'message': 'Diagnosis already exists',
                        'existing_id': existing.id
                    })
                    continue

                diagnosis = Diagnosis(
                    user_id=user_id,
                    image_path=diag_data.get('image_path'),
                    disease_name=diag_data.get('disease_name'),
                    confidence=diag_data.get('confidence'),
                    latitude=diag_data.get('latitude'),
                    longitude=diag_data.get('longitude'),
                    location_name=diag_data.get('location_name'),
                    is_offline=True,
                    cloud_review_status='pending',
                    pesticide_recommendation=json.dumps(diag_data.get('pesticide_recommendation')) 
                    if diag_data.get('pesticide_recommendation') else None,
                    notes=diag_data.get('notes'),
                    created_at=datetime.fromisoformat(diag_data['created_at'].replace('Z', '+00:00'))
                    if diag_data.get('created_at') else datetime.utcnow(),
                    synced_at=datetime.utcnow()
                )
                
                db.session.add(diagnosis)
                db.session.commit()

                results['success'].append({
                    'offline_id': offline_id,
                    'new_id': diagnosis.id,
                    'disease_name': diagnosis.disease_name
                })

            except Exception as e:
                db.session.rollback()
                results['failed'].append({
                    'offline_id': diag_data.get('id') or diag_data.get('offline_id'),
                    'error': str(e)
                })

        return jsonify({
            'timestamp': datetime.utcnow().isoformat(),
            'user_id': user_id,
            'device_id': device_id,
            'total_received': len(diagnoses),
            'success_count': len(results['success']),
            'failed_count': len(results['failed']),
            'skipped_count': len(results['skipped']),
            'results': results
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@sync.route('/pending', methods=['GET'])
def get_pending_reviews():
    try:
        user_id = request.args.get('user_id')
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)

        query = Diagnosis.query.filter(
            Diagnosis.cloud_review_status == 'pending'
        )
        
        if user_id:
            query = query.filter_by(user_id=user_id)

        total_count = query.count()
        pending = query.order_by(Diagnosis.created_at.desc()).offset(offset).limit(limit).all()

        return jsonify({
            'total_count': total_count,
            'limit': limit,
            'offset': offset,
            'pending_reviews': [d.to_dict() for d in pending]
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@sync.route('/review', methods=['POST'])
def batch_review():
    try:
        data = request.get_json()
        
        if not data or 'reviews' not in data:
            return jsonify({'error': 'No reviews data provided'}), 400

        reviews = data['reviews']
        reviewer_id = data.get('reviewer_id')

        if not isinstance(reviews, list):
            return jsonify({'error': 'reviews must be a list'}), 400

        results = {
            'success': [],
            'failed': []
        }

        for review in reviews:
            try:
                diagnosis_id = review.get('diagnosis_id')
                status = review.get('status')
                comment = review.get('comment', '')

                if not diagnosis_id or not status:
                    results['failed'].append({
                        'diagnosis_id': diagnosis_id,
                        'error': 'diagnosis_id and status are required'
                    })
                    continue

                diagnosis = Diagnosis.query.get(diagnosis_id)
                
                if not diagnosis:
                    results['failed'].append({
                        'diagnosis_id': diagnosis_id,
                        'error': 'Diagnosis not found'
                    })
                    continue

                if status not in ['approved', 'rejected', 'pending']:
                    results['failed'].append({
                        'diagnosis_id': diagnosis_id,
                        'error': 'Invalid status. Must be approved, rejected, or pending'
                    })
                    continue

                diagnosis.cloud_review_status = status
                diagnosis.cloud_review_comment = comment
                diagnosis.synced_at = datetime.utcnow()

                db.session.commit()

                results['success'].append({
                    'diagnosis_id': diagnosis_id,
                    'status': status
                })

            except Exception as e:
                db.session.rollback()
                results['failed'].append({
                    'diagnosis_id': review.get('diagnosis_id'),
                    'error': str(e)
                })

        return jsonify({
            'timestamp': datetime.utcnow().isoformat(),
            'reviewer_id': reviewer_id,
            'total_received': len(reviews),
            'success_count': len(results['success']),
            'failed_count': len(results['failed']),
            'results': results
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@sync.route('/sync-status', methods=['GET'])
def get_sync_status():
    try:
        user_id = request.args.get('user_id')
        last_sync_time = request.args.get('last_sync_time')

        query = Diagnosis.query
        if user_id:
            query = query.filter_by(user_id=user_id)

        total_count = query.count()
        offline_count = query.filter_by(is_offline=True).count()
        pending_count = query.filter_by(cloud_review_status='pending').count()
        approved_count = query.filter_by(cloud_review_status='approved').count()
        rejected_count = query.filter_by(cloud_review_status='rejected').count()

        if last_sync_time:
            try:
                from datetime import datetime, timezone
                last_sync = datetime.fromisoformat(last_sync_time.replace('Z', '+00:00'))
                
                new_or_updated = query.filter(
                    (Diagnosis.created_at >= last_sync) |
                    (Diagnosis.synced_at >= last_sync)
                ).count()
            except:
                new_or_updated = None
        else:
            new_or_updated = None

        return jsonify({
            'timestamp': datetime.utcnow().isoformat(),
            'user_id': user_id,
            'statistics': {
                'total_diagnoses': total_count,
                'offline_diagnoses': offline_count,
                'online_diagnoses': total_count - offline_count,
                'pending_review': pending_count,
                'approved': approved_count,
                'rejected': rejected_count
            },
            'new_or_updated_since_last_sync': new_or_updated
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@sync.route('/pull-updates', methods=['GET'])
def pull_updates():
    try:
        user_id = request.args.get('user_id')
        last_sync_time = request.args.get('last_sync_time')
        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)

        query = Diagnosis.query
        if user_id:
            query = query.filter_by(user_id=user_id)

        if last_sync_time:
            try:
                from datetime import datetime, timezone
                last_sync = datetime.fromisoformat(last_sync_time.replace('Z', '+00:00'))
                query = query.filter(
                    (Diagnosis.created_at >= last_sync) |
                    (Diagnosis.synced_at >= last_sync)
                )
            except:
                pass

        total_count = query.count()
        updates = query.order_by(Diagnosis.updated_at.desc() if hasattr(Diagnosis, 'updated_at') else Diagnosis.created_at.desc()).offset(offset).limit(limit).all()

        return jsonify({
            'timestamp': datetime.utcnow().isoformat(),
            'last_sync_time': last_sync_time,
            'total_updates': total_count,
            'limit': limit,
            'offset': offset,
            'updates': [d.to_dict() for d in updates]
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

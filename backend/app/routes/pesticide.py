from flask import Blueprint, request, jsonify, current_app
from datetime import datetime

from app import db
from app.models import Pesticide
from app.services.pesticide_recommendation import PesticideRecommendationService

pesticide = Blueprint('pesticide', __name__)


@pesticide.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'pesticide_service'
    })


@pesticide.route('/', methods=['GET'])
def list_pesticides():
    try:
        pesticide_service = PesticideRecommendationService()
        all_pesticides = pesticide_service.load_pesticides(
            current_app.config['PESTICIDES_DATA_PATH']
        )

        db_pesticides = Pesticide.query.all()
        for p in db_pesticides:
            p_dict = p.to_dict()
            if p.target_diseases:
                try:
                    import json
                    p_dict['target_diseases'] = json.loads(p.target_diseases)
                except:
                    pass
            if p.precautions:
                try:
                    import json
                    p_dict['precautions'] = json.loads(p.precautions)
                except:
                    pass
            all_pesticides.append(p_dict)

        return jsonify({
            'count': len(all_pesticides),
            'pesticides': all_pesticides
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@pesticide.route('/recommend', methods=['GET', 'POST'])
def get_recommendation():
    try:
        if request.method == 'GET':
            disease_name = request.args.get('disease_name')
            severity = request.args.get('severity', type=float)
            plant_type = request.args.get('plant_type')
        else:
            data = request.get_json()
            disease_name = data.get('disease_name')
            severity = data.get('severity')
            plant_type = data.get('plant_type')

        if not disease_name:
            return jsonify({'error': 'disease_name is required'}), 400

        pesticide_service = PesticideRecommendationService()
        pesticide_service.load_pesticides(current_app.config['PESTICIDES_DATA_PATH'])

        recommendation = pesticide_service.recommend_for_disease(
            disease_name,
            severity=severity,
            plant_type=plant_type
        )

        if not recommendation:
            return jsonify({
                'message': f'No specific pesticide recommendation found for: {disease_name}',
                'general_recommendation': {
                    'general_advice': [
                        "建议咨询当地植保站或农业专家",
                        "可考虑使用广谱性杀菌剂如代森锰锌、多菌灵等",
                        "注意按照产品说明书正确使用"
                    ],
                    'prevention_tips': [
                        "及时清除病株残体，减少病源",
                        "加强通风透光，降低湿度",
                        "合理施肥，增强植株抗病能力"
                    ]
                }
            })

        return jsonify(recommendation)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@pesticide.route('/<int:pesticide_id>', methods=['GET'])
def get_pesticide(pesticide_id):
    try:
        pesticide = Pesticide.query.get_or_404(pesticide_id)
        p_dict = pesticide.to_dict()
        
        if pesticide.target_diseases:
            try:
                import json
                p_dict['target_diseases'] = json.loads(pesticide.target_diseases)
            except:
                pass
        if pesticide.precautions:
            try:
                import json
                p_dict['precautions'] = json.loads(pesticide.precautions)
            except:
                pass
        
        return jsonify(p_dict)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@pesticide.route('/search', methods=['GET'])
def search_pesticides():
    try:
        query = request.args.get('q', '').strip()
        disease = request.args.get('disease')
        category = request.args.get('category')

        pesticide_service = PesticideRecommendationService()
        all_pesticides = pesticide_service.load_pesticides(
            current_app.config['PESTICIDES_DATA_PATH']
        )

        db_pesticides = Pesticide.query.all()
        for p in db_pesticides:
            p_dict = p.to_dict()
            if p.target_diseases:
                try:
                    import json
                    p_dict['target_diseases'] = json.loads(p.target_diseases)
                except:
                    pass
            all_pesticides.append(p_dict)

        filtered = all_pesticides

        if query:
            filtered = [
                p for p in filtered
                if query.lower() in p.get('name', '').lower() or
                   query.lower() in p.get('active_ingredient', '').lower() or
                   query.lower() in p.get('brand', '').lower()
            ]

        if category:
            filtered = [
                p for p in filtered
                if category.lower() in p.get('category', '').lower()
            ]

        if disease:
            filtered = [
                p for p in filtered
                if disease.lower() in str(p.get('target_diseases', [])).lower()
            ]

        return jsonify({
            'query': query,
            'disease': disease,
            'category': category,
            'count': len(filtered),
            'pesticides': filtered
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@pesticide.route('/categories', methods=['GET'])
def get_categories():
    try:
        pesticide_service = PesticideRecommendationService()
        all_pesticides = pesticide_service.load_pesticides(
            current_app.config['PESTICIDES_DATA_PATH']
        )

        db_pesticides = Pesticide.query.all()
        for p in db_pesticides:
            all_pesticides.append(p.to_dict())

        categories = set()
        for p in all_pesticides:
            cat = p.get('category')
            if cat:
                categories.add(cat)

        return jsonify({
            'count': len(categories),
            'categories': sorted(list(categories))
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

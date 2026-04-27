import os
import json
from typing import List, Dict, Optional

from app import db
from app.models import Pesticide, Disease


class PesticideRecommendationService:
    _instance = None
    _pesticides_data = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load_pesticides(self, pesticides_data_path):
        if self._pesticides_data is None:
            if os.path.exists(pesticides_data_path):
                with open(pesticides_data_path, 'r', encoding='utf-8') as f:
                    self._pesticides_data = json.load(f)
            else:
                self._pesticides_data = self._get_default_pesticides()
                os.makedirs(os.path.dirname(pesticides_data_path), exist_ok=True)
                with open(pesticides_data_path, 'w', encoding='utf-8') as f:
                    json.dump(self._pesticides_data, f, ensure_ascii=False, indent=2)
        
        return self._pesticides_data

    def _get_default_pesticides(self):
        return [
            {
                "name": "代森锰锌",
                "brand": "多种品牌",
                "active_ingredient": "代森锰锌 80%",
                "concentration": "80%可湿性粉剂",
                "category": "保护性杀菌剂",
                "target_diseases": [
                    "早疫病", "晚疫病", "叶斑病", "炭疽病", "霜霉病", "黑星病"
                ],
                "usage_method": "叶面喷雾",
                "dosage": "800-1000倍液",
                "safety_interval": "15天",
                "precautions": [
                    "不能与铜制剂及碱性农药混用",
                    "作物收获前15天停止使用",
                    "对鱼类有毒，避免污染水源"
                ]
            },
            {
                "name": "多菌灵",
                "brand": "多种品牌",
                "active_ingredient": "多菌灵 50%",
                "concentration": "50%可湿性粉剂",
                "category": "内吸性杀菌剂",
                "target_diseases": [
                    "枯萎病", "炭疽病", "叶斑病", "白粉病", "纹枯病", "菌核病"
                ],
                "usage_method": "叶面喷雾、土壤处理、种子处理",
                "dosage": "500-800倍液",
                "safety_interval": "15天",
                "precautions": [
                    "不能与强碱性农药混用",
                    "长期使用可能产生抗药性",
                    "避免在花期使用"
                ]
            },
            {
                "name": "甲基托布津（甲基硫菌灵）",
                "brand": "日本曹达",
                "active_ingredient": "甲基硫菌灵 70%",
                "concentration": "70%可湿性粉剂",
                "category": "内吸性杀菌剂",
                "target_diseases": [
                    "白粉病", "炭疽病", "叶斑病", "黑星病", "轮纹病", "褐斑病"
                ],
                "usage_method": "叶面喷雾",
                "dosage": "1000-1200倍液",
                "safety_interval": "14天",
                "precautions": [
                    "不能与铜制剂混用",
                    "可与大多数杀虫剂、杀螨剂混用",
                    "连续使用易产生抗药性"
                ]
            },
            {
                "name": "百菌清",
                "brand": "先正达",
                "active_ingredient": "百菌清 75%",
                "concentration": "75%可湿性粉剂",
                "category": "保护性杀菌剂",
                "target_diseases": [
                    "霜霉病", "疫病", "炭疽病", "叶斑病", "黑星病", "锈病"
                ],
                "usage_method": "叶面喷雾",
                "dosage": "600-800倍液",
                "safety_interval": "7天",
                "precautions": [
                    "对鱼类毒性大，禁止污染水源",
                    "不能与强碱性农药混用",
                    "梨、柿、梅等作物敏感"
                ]
            },
            {
                "name": "嘧霉胺",
                "brand": "拜耳",
                "active_ingredient": "嘧霉胺 40%",
                "concentration": "40%悬浮剂",
                "category": "内吸性杀菌剂",
                "target_diseases": [
                    "灰霉病", "菌核病"
                ],
                "usage_method": "叶面喷雾、烟雾剂",
                "dosage": "1000-1500倍液",
                "safety_interval": "3天",
                "precautions": [
                    "花期使用安全",
                    "不能与强碱性农药混用",
                    "蚕豆、樱桃等作物敏感"
                ]
            },
            {
                "name": "苯醚甲环唑",
                "brand": "先正达",
                "active_ingredient": "苯醚甲环唑 10%",
                "concentration": "10%水分散粒剂",
                "category": "内吸性杀菌剂",
                "target_diseases": [
                    "白粉病", "锈病", "叶斑病", "炭疽病", "黑星病", "纹枯病"
                ],
                "usage_method": "叶面喷雾",
                "dosage": "2000-3000倍液",
                "safety_interval": "7天",
                "precautions": [
                    "避免与铜制剂混用",
                    "作物苗期慎用",
                    "建议与其他杀菌剂轮换使用"
                ]
            },
            {
                "name": "戊唑醇",
                "brand": "拜耳",
                "active_ingredient": "戊唑醇 43%",
                "concentration": "43%悬浮剂",
                "category": "内吸性杀菌剂",
                "target_diseases": [
                    "白粉病", "锈病", "纹枯病", "赤霉病", "黑穗病", "叶斑病"
                ],
                "usage_method": "叶面喷雾、种子处理",
                "dosage": "3000-4000倍液",
                "safety_interval": "21天",
                "precautions": [
                    "高剂量可能抑制作物生长",
                    "不能与强碱性农药混用",
                    "建议轮换使用"
                ]
            },
            {
                "name": "啶酰菌胺",
                "brand": "巴斯夫",
                "active_ingredient": "啶酰菌胺 50%",
                "concentration": "50%水分散粒剂",
                "category": "内吸性杀菌剂",
                "target_diseases": [
                    "灰霉病", "白粉病", "菌核病", "叶斑病"
                ],
                "usage_method": "叶面喷雾",
                "dosage": "1500-2000倍液",
                "safety_interval": "3天",
                "precautions": [
                    "花期使用安全",
                    "与多菌灵等无交互抗性",
                    "建议轮换使用"
                ]
            },
            {
                "name": "吡唑醚菌酯",
                "brand": "巴斯夫",
                "active_ingredient": "吡唑醚菌酯 25%",
                "concentration": "25%乳油",
                "category": "保护性兼治疗性杀菌剂",
                "target_diseases": [
                    "白粉病", "霜霉病", "炭疽病", "叶斑病", "锈病", "疫病"
                ],
                "usage_method": "叶面喷雾",
                "dosage": "1500-2000倍液",
                "safety_interval": "3天",
                "precautions": [
                    "具有植物保健作用",
                    "不能与强碱性农药混用",
                    "建议轮换使用"
                ]
            },
            {
                "name": "氟硅唑",
                "brand": "杜邦",
                "active_ingredient": "氟硅唑 40%",
                "concentration": "40%乳油",
                "category": "内吸性杀菌剂",
                "target_diseases": [
                    "白粉病", "锈病", "黑星病", "叶斑病", "炭疽病"
                ],
                "usage_method": "叶面喷雾",
                "dosage": "8000-10000倍液",
                "safety_interval": "7天",
                "precautions": [
                    "高活性，注意使用剂量",
                    "作物敏感时期慎用",
                    "建议轮换使用"
                ]
            }
        ]

    def recommend_for_disease(self, disease_name: str, severity: float = None, 
                               plant_type: str = None) -> Optional[Dict]:
        matched_pesticides = []
        
        if self._pesticides_data:
            for pesticide in self._pesticides_data:
                target_diseases = pesticide.get('target_diseases', [])
                if self._disease_matches(disease_name, target_diseases):
                    matched_pesticides.append(pesticide)

        db_pesticides = Pesticide.query.all()
        for p in db_pesticides:
            target_diseases = []
            if p.target_diseases:
                try:
                    target_diseases = json.loads(p.target_diseases) if isinstance(p.target_diseases, str) else p.target_diseases
                except:
                    target_diseases = [p.target_diseases]
            
            if self._disease_matches(disease_name, target_diseases):
                pesticide_dict = p.to_dict()
                if p.target_diseases:
                    try:
                        pesticide_dict['target_diseases'] = json.loads(p.target_diseases) if isinstance(p.target_diseases, str) else p.target_diseases
                    except:
                        pass
                if p.precautions:
                    try:
                        pesticide_dict['precautions'] = json.loads(p.precautions) if isinstance(p.precautions, str) else p.precautions
                    except:
                        pass
                matched_pesticides.append(pesticide_dict)

        if not matched_pesticides:
            return None

        recommendations = {
            'disease_name': disease_name,
            'severity': severity,
            'plant_type': plant_type,
            'primary_recommendation': matched_pesticides[0] if matched_pesticides else None,
            'alternative_recommendations': matched_pesticides[1:3] if len(matched_pesticides) > 1 else [],
            'application_guidance': self._generate_guidance(disease_name, severity, plant_type)
        }

        return recommendations

    def _disease_matches(self, disease_name: str, target_diseases: List[str]) -> bool:
        if not target_diseases:
            return False
            
        disease_lower = disease_name.lower()
        for target in target_diseases:
            target_lower = target.lower()
            if target_lower in disease_lower or disease_lower in target_lower:
                return True
            
            if self._keyword_match(disease_lower, target_lower):
                return True
        
        return False

    def _keyword_match(self, disease: str, target: str) -> bool:
        keywords_map = {
            '灰霉': ['灰霉'],
            '白粉': ['白粉'],
            '霜霉': ['霜霉'],
            '炭疽': ['炭疽'],
            '叶斑': ['叶斑', '斑点'],
            '锈病': ['锈'],
            '疫病': ['疫'],
            '黑星': ['黑星'],
            '纹枯': ['纹枯'],
            '枯萎': ['枯萎'],
            '菌核': ['菌核']
        }

        for keyword, variants in keywords_map.items():
            if any(v in disease for v in variants) and any(v in target for v in variants):
                return True
        
        return False

    def _generate_guidance(self, disease_name: str, severity: float, plant_type: str) -> Dict:
        guidance = {
            'general_advice': [],
            'severity_based': [],
            'prevention_tips': []
        }

        if severity is None:
            guidance['general_advice'].append("建议每7-10天喷药一次，连续喷药2-3次")
            guidance['general_advice'].append("喷药时注意叶片正反面均匀喷雾")
        elif severity < 20:
            guidance['severity_based'].append("病情较轻，可使用保护性杀菌剂")
            guidance['severity_based'].append("建议间隔10-14天喷药一次，连续2次")
        elif severity < 50:
            guidance['severity_based'].append("病情中等，建议使用内吸性杀菌剂")
            guidance['severity_based'].append("建议间隔7-10天喷药一次，连续2-3次")
        else:
            guidance['severity_based'].append("病情严重，建议使用治疗性杀菌剂并加大剂量")
            guidance['severity_based'].append("建议间隔5-7天喷药一次，连续3次")
            guidance['severity_based'].append("可考虑两种不同作用机制的杀菌剂混用")

        guidance['prevention_tips'].extend([
            "及时清除病株残体，减少病源",
            "加强通风透光，降低湿度",
            "合理施肥，增强植株抗病能力",
            "避免连作，实行轮作",
            "注意排水，避免积水"
        ])

        return guidance

    def get_pesticide_by_name(self, name: str) -> Optional[Dict]:
        if self._pesticides_data:
            for pesticide in self._pesticides_data:
                if name.lower() in pesticide.get('name', '').lower():
                    return pesticide
        
        db_pesticide = Pesticide.query.filter(Pesticide.name.contains(name)).first()
        if db_pesticide:
            return db_pesticide.to_dict()
        
        return None

    def list_all_pesticides(self) -> List[Dict]:
        all_pesticides = []
        
        if self._pesticides_data:
            all_pesticides.extend(self._pesticides_data)
        
        db_pesticides = Pesticide.query.all()
        for p in db_pesticides:
            p_dict = p.to_dict()
            if p.target_diseases:
                try:
                    p_dict['target_diseases'] = json.loads(p.target_diseases)
                except:
                    pass
            all_pesticides.append(p_dict)
        
        return all_pesticides

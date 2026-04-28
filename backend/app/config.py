import os

from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'chongzi-pest-detection-secret-key-2024'
    
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    UPLOAD_FOLDER = os.path.join(basedir, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'webp'}
    
    MODEL_PATH = os.environ.get('MODEL_PATH') or \
        os.path.join(basedir, '..', 'ml', 'saved_models', 'resnet50_pest_detection.pth')
    
    MODEL_LABELS_PATH = os.environ.get('MODEL_LABELS_PATH') or \
        os.path.join(basedir, '..', 'data', 'diseases', 'labels.json')
    
    GPS_DATA_PATH = os.environ.get('GPS_DATA_PATH') or \
        os.path.join(basedir, '..', 'data', 'gps_data', 'regions.json')
    
    PESTICIDES_DATA_PATH = os.environ.get('PESTICIDES_DATA_PATH') or \
        os.path.join(basedir, '..', 'data', 'pesticides', 'pesticides.json')
    
    DISEASES_DATA_PATH = os.environ.get('DISEASES_DATA_PATH') or \
        os.path.join(basedir, '..', 'data', 'diseases', 'diseases.json')
    
    CONFIDENCE_THRESHOLD = float(os.environ.get('CONFIDENCE_THRESHOLD') or 0.6)
    
    OFFLINE_MODE = os.environ.get('OFFLINE_MODE', 'False').lower() in ('true', '1', 't')
    
    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

from sqlalchemy import create_engine

class Config(object):
    SECRET_KEY = "ClaveSecretaPizzas"
    SESSION_COOKIE_SECURE = False

class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:root@localhost/examepizzas'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

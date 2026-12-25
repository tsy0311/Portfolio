import os

class Config:
    # SECRET_KEY is read from the environment in create_app (required, no fallback)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///portfolio.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

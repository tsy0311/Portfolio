import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or os.urandom(32).hex()  # set SECRET_KEY in production so sessions survive restarts
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///portfolio.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Public sign-up is off. The first account (when the DB has no users) becomes the admin.
    ALLOW_REGISTRATION = os.environ.get('ALLOW_REGISTRATION') == '1'

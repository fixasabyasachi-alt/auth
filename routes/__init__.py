"""
SynDex Auth Platform - Route Blueprints Registration
"""

from flask import Flask
from .pages import pages_bp
from .auth_api import auth_bp
from .platform_api import platform_bp
from .public_v1_api import v1_bp
from .sdk_api import sdk_bp
from .files_api import files_bp
from .discord_bot_api import discord_bp, discord_interactions_bp


def register_blueprints(app: Flask):
    app.register_blueprint(pages_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(platform_bp)
    app.register_blueprint(v1_bp)
    app.register_blueprint(sdk_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(discord_bp)
    app.register_blueprint(discord_interactions_bp)

    # Register platform_bp with legacy /api/auth-platform prefix as well
    from .platform_api import platform_bp as legacy_platform_bp
    app.register_blueprint(legacy_platform_bp, url_prefix="/api/auth-platform", name="legacy_auth_platform")

from flask import jsonify
from werkzeug.exceptions import HTTPException


HTTP_MESSAGES = {
    404: "We couldn't find that.",
    405: "That isn't possible here.",
    413: "That's too much data to send at once.",
}


class ApiError(Exception):
    """Returned to the client as {"error", "code", "fields"}.

    `fields` maps form field names to messages shown next to the inputs.
    """

    def __init__(self, message, status=400, code="bad_request", fields=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.fields = fields or {}


def validation_error(fields):
    return ApiError("Please check the highlighted fields.", 400, "validation", fields)


def auth_required_error():
    return ApiError("Please log in to continue.", 401, "auth_required")


def not_found_error(what):
    return ApiError(f"This {what} no longer exists.", 404, "not_found")


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        body = {"error": error.message, "code": error.code, "fields": error.fields}
        return jsonify(body), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        # Werkzeug's own descriptions are written for developers.
        message = HTTP_MESSAGES.get(error.code, "Something went wrong. Please try again.")
        body = {"error": message, "code": "http_error", "fields": {}}
        return jsonify(body), error.code

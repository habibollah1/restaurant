"""
OpenAPI authentication extensions for this project.

Overrides SimpleJWT's default spectacular scheme so Swagger UI documents the
real header format: `Authorization: JWT <access-token>` (apiKey, not Bearer).
"""

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class SimpleJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "rest_framework_simplejwt.authentication.JWTAuthentication"
    name = "jwtAuth"
    priority = 10

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "header",
            "name": "Authorization",
            "description": (
                "JWT access token for this API. "
                "The header value MUST start with `JWT ` (including the space), "
                "followed by the access token. "
                "Example: `JWT eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`. "
                "Do not use the Bearer prefix; Swagger UI sends this header as typed."
            ),
        }

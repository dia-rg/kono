from functools import wraps

from flask_jwt_extended import (
    verify_jwt_in_request,
    get_jwt,
    get_jwt_identity
)

from ..errors.exceptions import ApiError
from ..utils.user import get_session_user

def require_access_token_m2m(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        verify_jwt_in_request(
            locations=["headers"],
            refresh=False
        )

        claims = get_jwt()

        if claims.get("type") != "access":
            raise ApiError(
                code="INVALID_TOKEN",
                message="Access token required",
                status_code=401
            )

        jwt_identity = get_jwt_identity()

        return func(jwt_identity, *args, **kwargs)

    return wrapper


def require_access_token(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        verify_jwt_in_request(
            locations=["headers"],
            refresh=False
        )

        claims = get_jwt()

        if claims.get("type") != "access":
            raise ApiError(
                code="INVALID_TOKEN",
                message="Access token required",
                status_code=401
            )

        jwt_identity = get_jwt_identity()

        session_user = get_session_user(jwt_identity)

        return func(session_user, *args, **kwargs)

    return wrapper


def require_refresh_token(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        verify_jwt_in_request(
            locations=["headers"],
            refresh=True
        )

        jwt_identity = get_jwt_identity()

        return func(jwt_identity, *args, **kwargs)

    return wrapper

from flask import Blueprint, request, json
from flask_jwt_extended import create_access_token, create_refresh_token
from ..decorators import response, auth
from ..utils import db, auth0, user
from ..utils.security import verify_secret
from uuid import UUID

from ..errors.exceptions import ApiError

auth_bp = Blueprint('auth', __name__)


@auth_bp.route("/", methods=["GET"])
@response.standardize
def health_check():
    return True


@auth_bp.route("/get_client_token", methods=["POST"])
@response.standardize
def get_token():
    try:
        grant_type = request.form.get("grant_type")

        if grant_type != "client_credentials":
            raise ApiError(
                code="UNSUPPORTED_GRANT_TYPE",
                message="grant_type must be client_credentials",
                status_code=400
            )

        auth = request.authorization

        if not auth:
            raise ApiError(
                code="INVALID_CLIENT",
                message="Client authentication is required",
                status_code=401
            )

        client_id = UUID(auth.username)
        client_secret = auth.password

        sp = "s_get_client_secret_hash"
        params = [client_id]
        results = db.execute_sp(sp, params)
        results = json.loads(results)
        client_secret_hash = results.get("client_secret_hash")

        # Verify secret against stored hash
        if not verify_secret(
                client_secret,
                client_secret_hash):
            raise ApiError(
                code="INVALID_CLIENT",
                message="Invalid client credentials",
                status_code=401
            )

        return {"access_token": create_access_token(identity=client_id)}

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def get_users_id_from_auth0_user_id(auth0_user_id):
    try:
        sp = "s_verify_auth0_user_id"
        params = [auth0_user_id]
        results = db.execute_sp(sp, params)

        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=401
            )

        results = json.loads(results)

        return results["users_id"]

    except Exception as e:
        raise Exception(e)


@auth_bp.route("/exchange_auth0_token", methods=["POST"])
@response.standardize
def exchange_auth0_token():
    try:

        data = request.json
        auth0_access_token = data["idToken"]

        auth0_user_id = auth0.validate_auth0_token(auth0_access_token)["sub"]

        users_id = get_users_id_from_auth0_user_id(auth0_user_id)

        session_user = user.get_session_user(users_id)

        return session_user | {"access_token": create_access_token(identity=users_id),
                               "refresh_token": create_refresh_token(identity=users_id)
                               }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@auth_bp.route("/refresh", methods=["GET"])
@auth.require_refresh_token
@response.standardize
def refresh(users_id):
    try:

        session_user = user.get_session_user(users_id)

        return session_user | {"access_token": create_access_token(identity=users_id),
                               "refresh_token": create_refresh_token(identity=users_id)
                               }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@auth_bp.route("/__session", methods=["POST"])
@response.standardize
def __session():
    try:
        data = request.json

        users_id = data["users_id"]

        session_user = user.get_session_user(users_id)

        return session_user | {"access_token": create_access_token(identity=users_id),
                               "refresh_token": create_refresh_token(identity=users_id)
                               }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

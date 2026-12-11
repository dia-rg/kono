from flask import Blueprint, request, json
from ..decorators import response, auth
from ..utils import db
from ..utils.security import generate_client_secret, hash_secret
from ..errors.exceptions import ApiError

client_bp = Blueprint('client', __name__, url_prefix="/client")


@client_bp.route("/generate_secret", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def save_client_secret(client_id):
    try:
        client_secret = generate_client_secret()
        client_secret_hash = hash_secret(client_secret)

        sp = "s_save_client_secret_hash"
        params = [client_id, client_secret_hash]
        db.execute_sp(sp, params)

        return client_secret

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@client_bp.route("/list", methods=["GET"])
@auth.require_access_token
@response.standardize
def get_client_list(session_user):
    try:
        if not session_user["role_id"] == 1:
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        sp = "s_get_client_list"
        params = []
        results = db.execute_sp(sp, params)

        results = json.loads(results) if results else None

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@client_bp.route("/<client_id>/user/list", methods=["GET"])
@auth.require_access_token
@response.standardize
def get_user_list(session_user, client_id):
    try:

        sp = "s_get_user_list"
        params = [client_id]
        results = db.execute_sp(sp, params)

        results = json.loads(results) if results else None

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


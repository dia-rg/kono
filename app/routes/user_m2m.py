from flask import Blueprint, request, json, current_app
from flask_jwt_extended import create_access_token
from ..decorators import response, auth
from ..utils import db, idscan, user, security
from ..errors.exceptions import ApiError
from datetime import timedelta


user_m2m_bp = Blueprint('user_m2m', __name__, url_prefix="/user_m2m")


def create_user(client_id, client_user_ref, data):
    try:
        sp = "s_create_user"
        params = [client_id, client_user_ref, data]
        results = db.execute_sp(sp, params)
        if results:
            results = json.loads(results)
            users_id = results.get("users_id")
            return users_id
        else:
            raise Exception("Error creating user in Kono!")

    except Exception as e:
        raise Exception(e)


def update_user(users_id, data):
    try:
        sp = "s_update_user"
        params = [users_id, data]
        db.execute_sp(sp, params)

    except Exception as e:
        raise Exception(e)


@user_m2m_bp.route("/<client_user_ref>/user_token", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def user_token(client_id, client_user_ref):
    try:
        return user.get_user_token(client_id, client_user_ref)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_m2m_bp.route("/<client_user_ref>/create", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def create_or_update_user(client_id, client_user_ref):
    try:
        users_id = None

        data = request.json

        kono_user = user.get_kono_user_from_client_ref(client_id, client_user_ref)

        if kono_user:
            users_id = kono_user.get("users_id")

        if users_id:
            update_user(users_id, json.dumps(data))
            action = "Updated"
        else:
            create_user(client_id, client_user_ref, json.dumps(data))
            action = "Created"

        return {"action": action}

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


# @user_m2m_bp.route("/<client_user_ref>/proofing_url", methods=["POST"])
# @auth.require_access_token_m2m
# @response.standardize
# def get_proofing_url(client_id, client_user_ref):
#     try:
#         users_id = None
#         idscan_applicant_id = None
#
#         data = request.json
#         redirect_url = data.get("redirect_url", None)
#
#         kono_user = user.get_kono_user_from_client_ref(client_id, client_user_ref)
#
#         if kono_user:
#             users_id = kono_user.get("users_id")
#             idscan_applicant_id = kono_user.get("idscan_applicant_id")
#
#         if users_id:
#             update_user(users_id, json.dumps(data))
#         else:
#             users_id = create_user(client_id, client_user_ref, json.dumps(data))
#
#         if not idscan_applicant_id:
#             idscan_applicant_id = idscan.create_applicant(data, users_id)
#
#         access_token = create_access_token(idscan_applicant_id)
#
#         redirect_url = current_app.config['KONO_PROOFING_URL'] if not redirect_url else redirect_url
#         redirect_url = f"{redirect_url}?token={access_token}"
#
#         return {"redirect_url": redirect_url}
#
#     except ApiError:
#         raise
#     except Exception as e:
#         raise Exception(e)


@user_m2m_bp.route("/<client_user_ref>/authenticator_url", methods=["POST"])
# @auth.require_access_token_m2m
@response.standardize
# def get_manage_token_url(client_id, client_user_ref):
def get_authenticator_url(client_user_ref):
    try:
        # todo: temp remove after testing
        client_id = "502BB6AB-B07A-440F-B1DD-D4A7AB4F3F0D"
        data = request.get_json(silent=True) or {}
        redirect_url = data.get("redirect_url", None)

        # check if this user already exists in KONO
        kono_user = user.get_kono_user_from_client_ref(client_id, client_user_ref)

        # get users_id of the kono user else create user
        users_id = kono_user["users_id"] if kono_user else create_user(client_id, client_user_ref, json.dumps(data))

        # get access_token that expires in 15 min
        access_token = create_access_token(users_id, expires_delta=timedelta(minutes=15))

        # for testing if payload has a redirect_url then use that
        redirect_url = current_app.config['KONO_AUTHENTICATOR_URL'] if not redirect_url else redirect_url
        redirect_url = f"{redirect_url}?token={access_token}"

        return {"redirect_url": redirect_url}

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_m2m_bp.route("/session_user", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def session_user(users_id):
    try:
        return user.get_session_user(users_id)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_m2m_bp.route("/<client_user_ref>/proofing_status", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def proofing_status(client_id, client_user_ref):
    try:
        kono_user = user.get_kono_user_from_client_ref(client_id, client_user_ref)

        if not kono_user:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        users_id = kono_user.get("users_id")

        sp = "s_get_proofing_status"
        params = [users_id]
        results = db.execute_sp(sp, params)
        results = json.loads(results) if results else None

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def get_proofing_completion_code(users_id):
    try:
        sp = "s_get_proofing_completion_code"
        params = [users_id]
        results = db.execute_sp(sp, params)
        results = json.loads(results) if results else None

        return results["proofing_completion_code"]

    except Exception as e:
        raise Exception(e)


@user_m2m_bp.route("/<client_user_ref>/verify_proofing_completion_code", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def verify_proofing_completion_code(client_id, client_user_ref):
    try:
        kono_user = user.get_kono_user_from_client_ref(client_id, client_user_ref)

        if not kono_user:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        users_id = kono_user.get("users_id")

        data = request.json

        code = data["proofing_completion_code"]
        code_hash = get_proofing_completion_code(users_id)

        if not security.verify_secret(
                code,
                code_hash):
            raise ApiError(
                code="INVALID_COMPLETION_CODE",
                message="Invalid proofing completion code",
                status_code=401
            )

        sp = "s_update_document_verified_datetime"
        params = [users_id]
        db.execute_sp(sp, params)

        return {
            "document_success": True
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

from flask import Blueprint, json
from ..decorators import response, auth
from ..utils import db, security
from ..errors.exceptions import ApiError


user_bp = Blueprint('user', __name__, url_prefix="/user")


@user_bp.route("/credential", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def get_user_credential(users_id):
    try:
        sp = "s_get_user_credential"
        params = [users_id]
        results = db.execute_sp(sp, params)

        results = json.loads(results) if results else None

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


# @user_bp.route("<users_id>/get_proofing_completion_code", methods=["GET"])
# @auth.require_access_token
# @response.standardize
# def get_proofing_completion_code(session_user, users_id):
#     try:
#         # users_id = session_user["users_id"]
#         code = security.generate_proofing_completion_code()
#         code_hash = security.hash_secret(code)
#
#         sp = "s_update_proofing_completion_code"
#         params = [users_id, code_hash]
#         db.execute_sp(sp, params)
#
#         return {
#             "proofing_completion_code": code
#         }
#
#     except ApiError:
#         raise
#     except Exception as e:
#         raise Exception(e)


@user_bp.route("/<users_id>", methods=["GET"])
@auth.require_access_token
@response.standardize
def get_user_detail(session_user, users_id):
    try:

        sp = "s_get_user_detail"
        params = [users_id]
        results = db.execute_sp(sp, params)

        results = json.loads(results) if results else None

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_bp.route("/<users_id>/deactivate", methods=["POST"])
@auth.require_access_token
@response.standardize
def deactivate_user(session_user, users_id):
    try:

        sp = "s_deactivate_user"
        params = [users_id]
        db.execute_sp(sp, params)

        return "Successfully deactivated user."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_bp.route("/<users_id>/activate", methods=["POST"])
@auth.require_access_token
@response.standardize
def activate_user(session_user, users_id):
    try:

        sp = "s_activate_user"
        params = [users_id]
        db.execute_sp(sp, params)

        return "Successfully activated user."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

from flask import Blueprint, json, request
from ..decorators import response, auth
from ..utils import db, authenticator_util, user
from ..errors.exceptions import ApiError
from ..decorators.audit import audit_trail
from ..enum.object_type import ObjectType


user_bp = Blueprint('user', __name__, url_prefix="/user")


@user_bp.route("/session_user", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def session_user(users_id):
    try:
        return user.get_session_user(users_id)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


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


@user_bp.route("/<users_id>/reset_account", methods=["GET"])
@auth.require_access_token
@response.standardize
def reset_account(session_user, users_id):
    try:
        is_self = session_user.get("users_id") == users_id
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if not (is_self or kono_admin):
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def reset_account_user():
            sp_ra = "s_reset_account_user"
            params_ra = [users_id]
            return db.execute_sp(sp_ra, params_ra)

        reset_account_user()

        for authenticator in authenticator_util.get_authenticator_list(users_id):
            authenticator_id = authenticator.get("authenticator_id")

            @audit_trail(
                users_id=users_id,
                object_type_id=ObjectType.AUTHENTICATOR.value,
                ref=authenticator_id
            )
            def reset_account_authenticator():
                sp_aa = "s_reset_account_authenticator"
                params_aa = [users_id, authenticator_id]
                return db.execute_sp(sp_aa, params_aa)

            reset_account_authenticator()

        return "User account reset successfully."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_bp.route("/<users_id>/suspend", methods=["POST"])
@auth.require_access_token
@response.standardize
def suspend_user(session_user, users_id):
    try:
        # is_self = session_user.get("users_id") == users_id
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if not kono_admin:
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        data = request.json
        is_suspended = data.get("is_suspended")
        suspended_text = "suspended" if is_suspended else "un-suspended"

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def suspend():
            sp = "s_suspend_user"
            params = [users_id, is_suspended]
            return db.execute_sp(sp, params)

        suspend()

        return f"Successfully {suspended_text} user."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_bp.route("/<users_id>/unlock", methods=["POST"])
@auth.require_access_token
@response.standardize
def unlock_user(session_user, users_id):
    try:
        # is_self = session_user.get("users_id") == users_id
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if kono_admin:
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        data = request.json
        unlock_note = data.get("unlock_note", None)

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def unlock():
            sp = "s_unlock_user"
            params = [users_id, unlock_note]
            return db.execute_sp(sp, params)

        unlock()

        return "Successfully unlocked user."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_bp.route("/email_address/update", methods=["POST"])
@auth.require_access_token
@response.standardize
def update_email_address(session_user):
    try:
        users_id = session_user.get("users_id")

        data = request.json
        email_address = data.get("email_address", None)

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def update_email():
            sp = "s_update_user_email_address"
            params = [users_id, email_address]
            return db.execute_sp(sp, params)

        update_email()

        return "Successfully updated email."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@user_bp.route("/phone/update", methods=["POST"])
@auth.require_access_token
@response.standardize
def update_phone_number(session_user):
    try:
        users_id = session_user.get("users_id")

        data = request.json
        phone = data.get("phone", None)

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def update_phone():
            sp = "s_update_user_phone"
            params = [users_id, phone]
            return db.execute_sp(sp, params)

        update_phone()

        return "Successfully updated phone."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


from flask import Blueprint, request, json
from ..decorators import response, auth
from ..utils import db
from ..utils.security import generate_client_secret, hash_secret
from ..errors.exceptions import ApiError
from ..decorators.audit import audit_trail
from ..enum.object_type import ObjectType

client_bp = Blueprint('client', __name__, url_prefix="/client")


@client_bp.route("/create/secret", methods=["GET"])
@auth.require_access_token
@response.standardize
def insert_client_secret(session_user):
    try:
        users_id = session_user.get("users_id")
        client_id = session_user.get("client_id")

        client_secret = generate_client_secret()
        client_secret_hash = hash_secret(client_secret)

        sp = "s_insert_client_secret"
        params = [client_id, users_id, client_secret_hash]
        db.execute_sp(sp, params)

        return client_secret

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@client_bp.route("/delete/secret/<client_secret_id>", methods=["GET"])
@auth.require_access_token
@response.standardize
def delete_client_secret(session_user, client_secret_id):
    try:
        users_id = session_user.get("users_id")
        client_id = session_user.get("client_id")

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.CLIENT_SECRET.value,
            ref=client_secret_id
        )
        def delete_secret():
            sp = "s_delete_client_secret"
            params = [client_id, client_secret_id]
            return db.execute_sp(sp, params)

        results = delete_secret()

        return json.loads(results)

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
        is_self = session_user.get("client_id") == client_id
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if not (is_self or kono_admin):
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        sp = "s_get_user_list"
        params = [client_id]
        results = db.execute_sp(sp, params)

        results = json.loads(results) if results else None

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@client_bp.route("/<client_id>", methods=["GET"])
@auth.require_access_token
@response.standardize
def get_client_detail(session_user, client_id):
    try:
        is_self = session_user.get("client_id") == client_id
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if not (is_self or kono_admin):
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        sp = "s_get_client_detail"
        params = [client_id]
        results = db.execute_sp(sp, params)

        results = json.loads(results) if results else None

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@client_bp.route("/<client_id>/return_url/update", methods=["POST"])
@auth.require_access_token
@response.standardize
def update_return_url(session_user, client_id):
    try:
        users_id = session_user.get("users_id")

        is_self = session_user.get("client_id") == client_id
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if not (is_self or kono_admin):
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        data = request.json
        return_url = data.get("return_url")
        return_url_change_reason = data.get("return_url_change_reason")

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.CLIENT.value,
            ref=client_id
        )
        def update_client_return_url():
            sp = "s_update_client_return_url"
            params = [client_id, return_url, return_url_change_reason]
            return db.execute_sp(sp, params)

        results = update_client_return_url()

        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="Results not found.",
                status_code=404
            )

        return json.loads(results)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@client_bp.route("/<client_id>/authorized_rep/update", methods=["POST"])
@auth.require_access_token
@response.standardize
def update_authorized_rep(session_user, client_id):
    try:
        users_id = session_user.get("users_id")

        # only KONO admins can update this field
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if not kono_admin:
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        data = request.json
        authorized_rep_name = data.get("authorized_rep_name")
        authorized_rep_email_address = data.get("authorized_rep_email_address")
        authorized_rep_change_reason = data.get("authorized_rep_change_reason")

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.CLIENT.value,
            ref=client_id
        )
        def update_client_authorized_rep():
            sp = "s_update_client_authorized_rep"
            params = [client_id, authorized_rep_name, authorized_rep_email_address, authorized_rep_change_reason]
            return db.execute_sp(sp, params)

        results = update_client_authorized_rep()

        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="Results not found.",
                status_code=404
            )

        return json.loads(results)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@client_bp.route("/<client_id>/deactivate", methods=["POST"])
@auth.require_access_token
@response.standardize
def deactivate_client(session_user, client_id):
    try:
        users_id = session_user.get("users_id")
        kono_admin = True if session_user.get("role_id") in [1, 2] else False

        if not kono_admin:
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.CLIENT.value,
            ref=client_id
        )
        def deactivate():
            sp = "s_deactivate_client"
            params = [client_id]
            return db.execute_sp(sp, params)

        deactivate()

        return "Client deactivated."

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

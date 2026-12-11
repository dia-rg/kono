from flask_jwt_extended import create_access_token
from datetime import timedelta
from ..utils import db
import json
from ..errors.exceptions import ApiError


def get_session_user(users_id):
    try:
        sp = "s_get_session_user"
        params = [users_id]
        results = db.execute_sp(sp, params)

        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        results = json.loads(results)

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def get_user_token(client_id, client_user_ref, expires_delta_min=None):
    try:
        kono_user = get_kono_user_from_client_ref(client_id, client_user_ref)

        if not kono_user:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        users_id = kono_user.get("users_id")

        access_token = create_access_token(users_id, expires_delta=timedelta(
            minutes=expires_delta_min)) if expires_delta_min else create_access_token(users_id)

        return {
            "access_token": access_token
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def get_kono_user_from_client_ref(client_id, client_user_ref):
    try:
        sp = "s_get_kono_user_from_client_ref"
        params = [client_id, client_user_ref]
        results = db.execute_sp(sp, params)
        results = json.loads(results) if results else None

        return results

    except Exception as e:
        raise Exception(e)

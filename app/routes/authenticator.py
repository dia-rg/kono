import pyotp

from flask import Blueprint, request, json
from ..decorators import response, auth
from ..utils import db, encryption, user
from ..errors.exceptions import ApiError
from ..decorators.audit import audit_trail
from ..enum.object_type import ObjectType


authenticator_bp = Blueprint('authenticator', __name__, url_prefix="/authenticator")


@authenticator_bp.route("/validate/url", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def validate_authenticator_url(users_id):
    try:
        sp = "s_validate_authenticator_url"
        params = [users_id]
        results = db.execute_sp(sp, params)

        results = json.loads(results) if results else None
        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        return results

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@authenticator_bp.route("/setup", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def setup_authenticator(users_id):
    try:
        # get user details
        sp = "s_get_user_detail"
        params = [users_id]
        results = db.execute_sp(sp, params)

        # Generate a new random TOTP secret
        secret = pyotp.random_base32()

        # Create TOTP object
        totp = pyotp.TOTP(secret)

        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        results = json.loads(results)

        email_address = results["email_address"]
        client_name = results["client_name"]

        # Generate otpauth URL
        otp_url = totp.provisioning_uri(
            name=email_address,
            issuer_name=client_name
        )

        return {
            "secret": secret,
            "otp_url": otp_url
        }
    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@authenticator_bp.route("/enroll", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def enroll_authenticator(users_id):
    try:
        data = request.json

        secret = data.get("secret")
        code = data.get("code")

        if not secret or not code:
            raise ApiError(
                code="INVALID_REQUEST",
                message="Secret and code are required",
                status_code=400
            )

        # Make sure we're dealing with a 6-digit code
        if not code.isdigit() or len(code) != 6:
            raise ApiError(
                code="INVALID_CODE",
                message="Authentication code must be 6 digits",
                status_code=400
            )

        totp = pyotp.TOTP(secret)

        if not totp.verify(code):
            raise ApiError(
                code="INVALID_CODE",
                message="Invalid authentication code",
                status_code=401
            )
        else:
            # make a copy of request data
            payload = data.copy()

            encrypted_secret = encryption.encrypt_secret(secret)

            fingerprint = encryption.generate_secret_fingerprint(secret)

            payload["encrypted_secret"] = encrypted_secret
            payload["fingerprint"] = fingerprint

            # remove actual secret from payload
            payload.pop("secret")
            payload.pop("code")

            # add to the database
            sp = "s_enroll_authenticator"
            params = [users_id, json.dumps(payload)]
            db.execute_sp(sp, params)

            authenticators = get_authenticator_list(users_id)

        return authenticators

    except ApiError:
        raise
    except Exception as e:
        if "Violation of UNIQUE KEY constraint" in str(e):
            raise ApiError(
                code="DUPLICATE_RECORD",
                message="This code is already used, please generate a new code to register.",
                status_code=409
            )
        else:
            raise Exception(e)


@authenticator_bp.route("/verify", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def verify_authenticator(users_id):
    data = request.json

    code = data.get("code")
    provisional_only = data.get("provisional", False)

    if not code:
        raise ApiError(
            code="INVALID_REQUEST",
            message="Secret and code are required",
            status_code=400
        )

    # Make sure we're dealing with a 6-digit code
    if not code.isdigit() or len(code) != 6:
        raise ApiError(
            code="INVALID_CODE",
            message="Authentication code must be 6 digits",
            status_code=400
        )

    authenticators = get_authenticator_list(users_id, show_secret=True, provisional_only=provisional_only)

    for authenticator in authenticators:
        secret = encryption.decrypt_secret(authenticator["encrypted_secret"])

        totp = pyotp.TOTP(secret)

        if totp.verify(code):
            # add to the database last used
            authenticator_id = authenticator["authenticator_id"]
            insert_authenticator_usage(authenticator_id)

            if provisional_only:
                session_user = user.get_session_user(users_id)
                proofing_id = session_user.get("proofing_id")

                @audit_trail(
                    users_id=users_id,
                    object_type_id=ObjectType.PROOFING.value,
                    ref=proofing_id
                )
                def verification_success_update_proofing():
                    sp = "s_verification_success_update_proofing"
                    params = [proofing_id]
                    return db.execute_sp(sp, params)

                @audit_trail(
                    users_id=users_id,
                    object_type_id=ObjectType.USER.value,
                    ref=users_id
                )
                def verification_success_update_user():
                    sp = "s_verification_success_update_user"
                    params = [users_id]
                    return db.execute_sp(sp, params)

                @audit_trail(
                    users_id=users_id,
                    object_type_id=ObjectType.AUTHENTICATOR.value,
                    ref=authenticator_id
                )
                def verification_success_update_authenticator():
                    sp = "s_verification_success_update_authenticator"
                    params = [authenticator_id]
                    return db.execute_sp(sp, params)

                verification_success_update_proofing()
                verification_success_update_user()
                verification_success_update_authenticator()

            return {
                "verified": True
            }

    raise ApiError(
        code="INVALID_CODE",
        message="Invalid authentication code",
        status_code=401
    )


@authenticator_bp.route("/list", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def list_authenticator(users_id):
    try:
        return get_authenticator_list(users_id)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


# @authenticator_bp.route("/type/list", methods=["GET"])
# @auth.require_access_token_m2m
# @response.standardize
# def list_authenticator_type(users_id):
#     try:
#         sp = "s_get_authenticator_type"
#         params = []
#         results = db.execute_sp(sp, params)
#
#         results = json.loads(results) if results else None
#
#         return results
#
#     except ApiError:
#         raise
#     except Exception as e:
#         raise Exception(e)


def get_authenticator_list(users_id, show_secret=False, provisional_only=False):
    try:
        sp = "s_get_authenticator_list"
        params = [users_id, provisional_only]
        results = db.execute_sp(sp, params)

        authenticators = json.loads(results) if results else []

        if not show_secret:
            for authenticator in authenticators:
                authenticator.pop("encrypted_secret")

        return authenticators

    except Exception as e:
        raise Exception(e)


def insert_authenticator_usage(authenticator_id):
    try:
        sp = "s_insert_authenticator_usage"
        params = [authenticator_id]
        db.execute_sp(sp, params)

    except Exception as e:
        raise Exception(e)


@authenticator_bp.route("/<authenticator_id>/deactivate", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def deactivate_authenticator(users_id, authenticator_id):
    try:
        if access_to_authenticator(authenticator_id, users_id):
            sp = "s_deactivate_authenticator"
            params = [authenticator_id]
            db.execute_sp(sp, params)

            return "Authenticator deactivated successfully!"

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def access_to_authenticator(authenticator_id, users_id):
    try:
        sp = "s_check_authenticator_access"
        params = [authenticator_id, users_id]
        results = db.execute_sp(sp, params)

        if not results:
            raise ApiError(
                code="ACCESS_DENIED",
                message="User does not have access",
                status_code=401
            )

        return True

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

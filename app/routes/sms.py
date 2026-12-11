from flask import Blueprint, request, current_app
from ..decorators import response, auth
from ..errors.exceptions import ApiError
from ..utils.phone_risk import evaluate_phone_risk
from ..utils.twilio_client import twilio_client
from ..utils import user, db


sms_bp = Blueprint('sms', __name__, url_prefix="/sms")


@sms_bp.route("/send_otp", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def send_sms_code(users_id):
    try:
        session_user = user.get_session_user(users_id)

        phone = session_user["phone"]

        if not phone:
            raise ApiError(
                code="PHONE_REQUIRED",
                message="Phone number is required.",
                status_code=400
            )

        # --------------------------------
        # Phone risk assessment
        # --------------------------------

        # risk = evaluate_phone_risk(phone_number)

        # if not risk["allowed"]:
        #     raise ApiError(
        #         code="PHONE_VERIFICATION_BLOCKED",
        #         message="This phone number cannot be verified at this time.",
        #         status_code=403
        #     )

        # --------------------------------
        # Twilio Verify
        # --------------------------------

        try:

            verification = (
                twilio_client
                .verify
                .v2
                .services(
                    current_app.config["TWILIO_VERIFY_SERVICE_SID"]
                )
                .verifications
                .create(
                    to=f"+{phone}",
                    channel="sms"
                )
            )

        except Exception as error:

            # Log error internally
            current_app.logger.exception(error)

            raise ApiError(
                code="PHONE_VERIFICATION_FAILED",
                message="Unable to send verification code.",
                status_code=502
            )

        return {
            "sent": True,
            "status": verification.status
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@sms_bp.route("/verify_otp", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def verify_sms_code(users_id):
    try:

        data = request.get_json(silent=True) or {}

        session_user = user.get_session_user(users_id)

        phone = session_user["phone"]
        otp = data.get("otp")

        if not phone:
            raise ApiError(
                code="PHONE_REQUIRED",
                message="Phone number is required.",
                status_code=400
            )

        if not otp:
            raise ApiError(
                code="CODE_REQUIRED",
                message="Verification code is required.",
                status_code=400
            )

        if not otp.isdigit() or len(otp) != 6:
            raise ApiError(
                code="INVALID_CODE",
                message="Verification code must be 6 digits.",
                status_code=400
            )

        try:

            verification_check = (
                twilio_client
                .verify
                .v2
                .services(
                    current_app.config["TWILIO_VERIFY_SERVICE_SID"]
                )
                .verification_checks
                .create(
                    to=f"+{phone}",
                    code=otp
                )
            )

        except Exception as error:

            current_app.logger.exception(error)

            raise ApiError(
                code="PHONE_VERIFICATION_FAILED",
                message="Unable to verify the phone number.",
                status_code=502
            )

        if verification_check.status != "approved":
            raise ApiError(
                code="INVALID_VERIFICATION_CODE",
                message="Invalid verification code.",
                status_code=401
            )

        # --------------------------------
        # Phone successfully verified
        # --------------------------------

        # Update your database here
        phone_verified(users_id)

        return {
            "verified": True
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def phone_verified(users_id):
    try:
        sp = "s_update_phone_verified_datetime"
        params = [users_id]
        db.execute_sp(sp, params)

    except Exception as e:
        raise Exception(e)

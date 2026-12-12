from flask import Blueprint, request, current_app
from ..decorators import response, auth
from ..errors.exceptions import ApiError
from ..utils.twilio_client import twilio_client
from ..utils import db

sms_bp = Blueprint('sms', __name__, url_prefix="/sms")


@sms_bp.route("/phone/mobile_check", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def phone_mobile_check(users_id):
    try:
        data = request.json
        country_code = data["country_code"]
        phone = data["phone"]

        if not phone:
            raise ApiError(
                code="PHONE_REQUIRED",
                message="Phone number is required.",
                status_code=400
            )

        result = (
            twilio_client
            .lookups
            .v2
            .phone_numbers(f"+{country_code}{phone}")
            .fetch(fields="line_type_intelligence")
        )

        line_type_data = result.line_type_intelligence or {}
        line_type = line_type_data.get("type", "").lower()

        is_mobile = line_type == "mobile"

        if not is_mobile:
            raise ApiError(
                code="PHONE_MOBILE_CHECK_FAILED",
                message="Please enter a valid mobile number, VOIP numbers are not allowed.",
                status_code=401
            )

        return {
            "is_mobile": True
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@sms_bp.route("/send_otp", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def send_sms_code(users_id):
    try:
        data = request.json
        country_code = data["country_code"]
        phone = data["phone"]

        if not phone:
            raise ApiError(
                code="PHONE_REQUIRED",
                message="Phone number is required.",
                status_code=400
            )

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
                    to=f"+{country_code}{phone}",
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

        data = request.json
        country_code = data.get("country_code")
        phone = data.get("phone")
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
                    to=f"+{country_code}{phone}",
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
        update_phone(users_id, country_code, phone)

        return {
            "verified": True
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def update_phone(users_id, country_code, phone):
    try:
        sp = "s_update_phone"
        params = [users_id, country_code, phone]
        db.execute_sp(sp, params)

    except Exception as e:
        raise Exception(e)

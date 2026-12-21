import json
from flask_jwt_extended import create_access_token
from flask import Blueprint, request, current_app
from ..decorators import response, auth
from ..utils import db, user, idscan
from ..errors.exceptions import ApiError
from ..decorators.audit import audit_trail
from ..enum.object_type import ObjectType
from datetime import timedelta

proofing_bp = Blueprint('proofing', __name__, url_prefix="/proofing")


@proofing_bp.route("/url", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def get_proofing_url(users_id):
    try:
        session_user = user.get_session_user(users_id)
        idscan_applicant_id = session_user.get("idscan_applicant_id", None)

        data = request.get_json(silent=True) or {}
        redirect_url = data.get("redirect_url", None)

        if not idscan_applicant_id:
            idscan.create_applicant(session_user)

        access_token = create_access_token(users_id, expires_delta=timedelta(minutes=15))

        redirect_url = current_app.config['KONO_PROOFING_URL'] if not redirect_url else redirect_url
        redirect_url = f"{redirect_url}?token={access_token}"

        return {"redirect_url": redirect_url}

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/validate/url", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def validate_proofing_url(users_id):
    try:
        sp = "s_validate_proofing_url"
        params = [users_id]
        results = db.execute_sp(sp, params)

        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        results = json.loads(results)

        # get recently added proofing_id
        proofing_id = results.get("proofing_id")

        # add it to the user record
        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def update_user_with_proofing_details():
            sp_uu = "s_update_user_with_proofing_details"
            params_uu = [users_id, proofing_id]
            return db.execute_sp(sp_uu, params_uu)

        update_user_with_proofing_details()

        return True

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/schedule/meeting", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def schedule_meeting(users_id):
    try:
        data = request.json
        calendly_event_uuid = data.get("calendly_event_uuid")
        scheduled_datetime = data.get("scheduled_datetime")

        sp = "s_insert_video_proofing_record"
        params = [users_id, calendly_event_uuid, scheduled_datetime]
        results = db.execute_sp(sp, params)

        if not results:
            raise ApiError(
                code="ERROR_CREATING_PROOFING_RECORD",
                message="Error creating proofing record.",
                status_code=500
            )

        results = json.loads(results)

        # get recently added proofing_id
        proofing_id = results.get("proofing_id")

        # add it to the user record
        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def update_user_with_proofing_details():
            sp_uu = "s_update_user_with_proofing_details"
            params_uu = [users_id, proofing_id]
            return db.execute_sp(sp_uu, params_uu)

        update_user_with_proofing_details()

        return True

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/consent", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def update_proofing_consent(users_id):
    try:

        data = request.json

        proofing_consent = data.get("proofing_consent", False)

        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def _update_proofing_consent():
            sp = "s_update_proofing_consent"
            params = [users_id, proofing_consent]
            return db.execute_sp(sp, params)

        results = _update_proofing_consent()

        if not results:
            raise ApiError(
                code="ERROR_UPDATING_PROOFING_CONSENT",
                message="Error updating proofing consent.",
                status_code=404
            )

        return {
            "proofing_consent_updated": True
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/credential_term_accepted", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def credential_term_accepted(users_id):
    try:
        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.USER.value,
            ref=users_id
        )
        def update_credential_term_accepted():
            sp = "s_update_credential_term_accepted"
            params = [users_id]
            return db.execute_sp(sp, params)

        results = update_credential_term_accepted()

        if not results:
            raise ApiError(
                code="ERROR_UPDATING_CREDENTIAL_TERM_ACCEPTED",
                message="Error updating credential term accepted flag.",
                status_code=404
            )

        return {
            "credential_term_accepted": True
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/results", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def get_proofing_results(users_id):
    try:
        # get data from request
        data = request.json
        dmv_check = False

        idscan_applicant = user.get_session_user(users_id)
        proofing_id = idscan_applicant.get("proofing_id")

        applicant_first_name = idscan_applicant["first_name"]
        applicant_last_name = idscan_applicant["last_name"]

        first_name = data["document"]["firstName"]
        last_name = data["document"]["familyName"]

        first_name_valid = (
                applicant_first_name.strip().casefold()
                == first_name.strip().casefold()
        )

        last_name_valid = (
                applicant_last_name.strip().casefold()
                == last_name.strip().casefold()
        )

        users_id = data["referenceId"]
        face_valid = data["validationStatus"]["faceIsValid"]
        document_valid = data["validationStatus"]["documentIsValid"]
        anti_spoofing_valid = data["validationStatus"]["antiSpoofingIsValid"]

        document_validation_tests = data["documentValidationTests"]
        for test in document_validation_tests:
            if test["name"] == "DMVValidation":
                dmv_check = True if test["status"] == 1 else False
                break

        # update proofing record based on the results
        @audit_trail(
            users_id=users_id,
            object_type_id=ObjectType.PROOFING.value,
            ref=proofing_id
        )
        def update_proofing_record(proofing_status_id):
            sp = "s_update_unattended_proofing_record"
            params = [proofing_id,
                      face_valid,
                      document_valid,
                      anti_spoofing_valid,
                      first_name_valid,
                      last_name_valid,
                      dmv_check,
                      json.dumps(data),
                      proofing_status_id]
            return db.execute_sp(sp, params)

        if not (face_valid and document_valid and anti_spoofing_valid and first_name_valid and last_name_valid):

            # referred - means referred to a video proofing with agent
            update_proofing_record(proofing_status_id=3)

            # raise ApiError(
            #     code="UNSUCCESSFUL",
            #     message="ID Verification Unsuccessful",
            #     status_code=406
            # )
            return {
                "verified": False,
                "next_step": "schedule_video_call"
            }

        # pass
        update_proofing_record(proofing_status_id=1)

        return {
            "verified": True,
            "next_step": "enter_authenticator_code"
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/get_document_type", methods=["GET"])
@auth.require_access_token
@response.standardize
def get_document_type(session_user):
    try:
        sp = "get_document_type"
        params = []
        results = db.execute_sp(sp, params)

        return json.loads(results)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/get_document_state", methods=["GET"])
@auth.require_access_token
@response.standardize
def get_document_state(session_user):
    try:
        sp = "get_document_state"
        params = []
        results = db.execute_sp(sp, params)

        return json.loads(results)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/get_supporting_document", methods=["GET"])
@auth.require_access_token
@response.standardize
def get_supporting_document(session_user):
    try:
        sp = "get_supporting_document"
        params = []
        results = db.execute_sp(sp, params)

        return json.loads(results)

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

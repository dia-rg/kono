import json
from flask_jwt_extended import create_access_token
from flask import Blueprint, request, current_app
from ..decorators import response, auth
from ..utils import db, user, idscan
from ..errors.exceptions import ApiError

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

        access_token = create_access_token(users_id)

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

        return results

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

        sp = "s_update_proofing_consent"
        params = [users_id, proofing_consent]
        results = db.execute_sp(sp, params)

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

        sp = "s_update_credential_term_accepted"
        params = [users_id]
        results = db.execute_sp(sp, params)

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


# def get_idscan_applicant_detail(idscan_applicant_id):
#     try:
#         sp = "s_get_idscan_applicant_detail"
#         params = [idscan_applicant_id]
#         results = db.execute_sp(sp, params)
#
#         if not results:
#             raise ApiError(
#                 code="NOT_FOUND",
#                 message="User not found",
#                 status_code=404
#             )
#
#         results = json.loads(results)
#
#         return results
#
#     except Exception as e:
#         raise Exception(e)


@proofing_bp.route("/results", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def get_proofing_results(users_id):
    try:
        # get data from request
        data = request.get_json(silent=True) or {}
        dmv_check = False

        idscan_applicant = user.get_session_user(users_id)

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

        # update database
        sp = "s_insert_proofing_session"
        params = [users_id,
                  face_valid,
                  document_valid,
                  anti_spoofing_valid,
                  first_name_valid,
                  last_name_valid,
                  dmv_check,
                  json.dumps(data)]
        db.execute_sp(sp, params)

        if not (face_valid and document_valid and anti_spoofing_valid and first_name_valid and last_name_valid):
            raise ApiError(
                code="UNSUCCESSFUL",
                message="ID Verification Unsuccessful",
                status_code=406
            )

        return {
            "verified": True
        }

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

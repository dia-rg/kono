import json

from flask import Blueprint, request
from ..decorators import response, auth
from ..utils import db
from ..errors.exceptions import ApiError

proofing_bp = Blueprint('proofing', __name__, url_prefix="/proofing")


@proofing_bp.route("/validate/url", methods=["GET"])
@auth.require_access_token_m2m
@response.standardize
def validate_proofing_url(idscan_applicant_id):
    try:
        sp = "s_validate_proofing_url"
        params = [idscan_applicant_id]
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


def get_idscan_applicant_detail(idscan_applicant_id):
    try:
        sp = "s_get_idscan_applicant_detail"
        params = [idscan_applicant_id]
        results = db.execute_sp(sp, params)

        if not results:
            raise ApiError(
                code="NOT_FOUND",
                message="User not found",
                status_code=404
            )

        results = json.loads(results)

        return results

    except Exception as e:
        raise Exception(e)


@proofing_bp.route("/results", methods=["POST"])
@auth.require_access_token_m2m
@response.standardize
def get_proofing_results(idscan_applicant_id):
    try:
        # get data from request
        data = request.get_json(silent=True) or {}
        dmv_check = False

        idscan_applicant = get_idscan_applicant_detail(idscan_applicant_id)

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

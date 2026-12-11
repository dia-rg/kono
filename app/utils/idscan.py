from flask import render_template, current_app, json
from .http_client import external_request
from ..errors.exceptions import ApiError
from ..utils import db
from uuid import UUID


def create_applicant(user_data, users_id):
    try:
        user = user_data
        user["kono_users_id"] = users_id
        user["profile_id"] = current_app.config['IDSCAN_PROFILE_ID']

        private_key = current_app.config['IDSCAN_PRIVATE_KEY']
        applicants_url = current_app.config['IDSCAN_APPLICANTS_URL']

        payload = json.loads(render_template("idscan/create_applicant.json", data=user))

        headers = {
            "Authorization": f"Bearer {private_key}",
            "Content-Type": "application/json"
        }

        data = external_request(
            method="POST",
            url=applicants_url,
            headers=headers,
            json=payload
        )

        applicant_id = UUID(data.get("applicantId"))

        sp = "s_assign_idscan_applicant_id_to_user"
        params = [users_id, applicant_id]
        db.execute_sp(sp, params)

        return applicant_id

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)


def get_applicant_detail(applicant_id):
    try:
        private_key = current_app.config['IDSCAN_PRIVATE_KEY']
        applicants_url = current_app.config['IDSCAN_APPLICANTS_URL']

        headers = {
            "Authorization": f"Bearer {private_key}",
            "Content-Type": "application/json"
        }

        data = external_request(
            method="GET",
            url=f"{applicants_url}/{applicant_id}",
            headers=headers
        )

        return data

    except ApiError:
        raise
    except Exception as e:
        raise Exception(e)

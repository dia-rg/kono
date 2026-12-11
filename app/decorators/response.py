from functools import wraps
from flask import jsonify
from app.errors.exceptions import ApiError


def standardize(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        try:
            result = func(*args, **kwargs)

            # Endpoint returned:
            # return data
            if isinstance(result, tuple):
                data = result[0]
                status_code = result[1]
            else:
                data = result
                status_code = 200

            # todo: add db logging here
            # activity_sql = "s_insert_activity_log"
            # activity_params = [users_id, func.__name__, json.dumps(payload_for_log), json.dumps(args), json.dumps(kwargs)]
            # db.execute_sp_with_params(activity_sql, activity_params)

            return jsonify({
                "success": True,
                "data": data,
                "error": None
            }), status_code

        except ApiError as error:

            return jsonify({
                "success": False,
                "data": None,
                "error": {
                    "code": error.code,
                    "message": error.message,
                    "details": error.details
                }
            }), error.status_code

    return wrapper

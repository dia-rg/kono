import json
from functools import wraps
from ..utils import db


def _to_dict(value):
    """Convert stored procedure JSON output into a dictionary."""
    if not value:
        return {}

    if isinstance(value, dict):
        return value

    if isinstance(value, str):
        result = json.loads(value)
        return result if isinstance(result, dict) else {}

    raise ValueError("Unexpected object returned from database.")


def compare_obj(old_obj, new_obj, exclusion_keys=None):
    """Compare two dictionaries and return changed fields."""

    exclusion_keys = set(exclusion_keys or [])

    differences = {}

    all_keys = set(old_obj.keys()) | set(new_obj.keys())

    for key in all_keys:
        if key in exclusion_keys:
            continue

        old_val = old_obj.get(key)
        new_val = new_obj.get(key)

        if old_val != new_val:
            differences[key] = {
                "old": old_val,
                "new": new_val
            }

    return differences


def insert_audit_trail(users_id, obj_type_id, obj_ref, diff):
    """Insert field-level audit records."""

    if not diff:
        return True

    sql = "s_insert_audit_trail"

    for field_name, detail in diff.items():

        params = [
            users_id,
            obj_type_id,
            str(obj_ref),
            field_name,
            json.dumps(detail, default=str)
        ]

        db.execute_sp(sql, params)

    return True


def audit_trail(users_id, object_type_id, ref, skip=False):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            if skip:
                return func(*args, **kwargs)

            obj_sql = {
                1: (
                    "s_get_client_obj",
                    ["created_datetime"]
                ),
                2: (
                    "s_get_user_obj",
                    ["created_datetime"]
                ),
                3: (
                    "s_get_authenticator_obj",
                    ["created_datetime"]
                ),
                4: (
                    "s_get_proofing_obj",
                    ["inserted_datetime"]
                ),
                5: (
                    "s_get_client_secret_obj",
                    ["created_datetime"]
                )
            }

            config = obj_sql.get(object_type_id)

            if not config:
                raise ValueError(
                    f"Unsupported audit object type: {object_type_id}"
                )

            sql, exclusion_keys = config
            params = [ref]

            # Get object before update
            old = db.execute_sp(sql, params)
            old = _to_dict(old)

            # Execute business logic
            result = func(*args, **kwargs)

            # Get object after update
            new = db.execute_sp(sql, params)
            new = _to_dict(new)

            # Compare old and new objects
            diff = compare_obj(
                old,
                new,
                exclusion_keys=exclusion_keys
            )

            # Insert audit records only when something changed
            if diff:
                insert_audit_trail(
                    users_id,
                    object_type_id,
                    ref,
                    diff
                )

            return result

        return wrapper

    return decorator

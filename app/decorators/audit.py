from ..utils import db
from flask import json


def compare_obj(old_obj, new_obj, exclusion_keys=None):
    if exclusion_keys is None:
        exclusion_keys = []

    differences = {}
    all_keys = set(old_obj.keys()).union(set(new_obj.keys()))

    for key in all_keys:
        if key in exclusion_keys:
            continue

        old_val = old_obj.get(key, None)
        new_val = new_obj.get(key, None)

        if old_val != new_val:
            differences[key] = {
                "old": old_val,
                "new": new_val
            }

    return differences


def insert_audit_trail(users_id, obj_type_id, obj_ref, diff: dict):
    try:
        for d in diff:
            field_name = d
            detail = diff[d]
            params = [users_id, obj_type_id, obj_ref, field_name, json.dumps(detail)]
            sql = "sp_to_insert_audit_trail"
            db.execute_sp(sql, params)
        return True
    except Exception as e:
        raise Exception(e)


def audit_trail(users_id, object_type_id, ref, skip=False):
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                if not skip:
                    obj_sql = {
                        1: (f"sp_to_get_client_obj @key=", ["created_datetime"]),
                        2: (f"sp_to_get_user_obj @key=", ["created_datetime"])
                    }
                    sql, exclusion_keys = obj_sql.get(object_type_id)
                    params = [ref]

                    old = db.execute_sp(sql, params)
                    old = json.loads(old) if old else {}

                    # Execute the wrapped function
                    result = func(*args, **kwargs)

                    # Log the result after executing the function
                    new = db.execute_sp(sql, params)
                    new = json.loads(new) if old else {}

                    diff = compare_obj(old, new, exclusion_keys=exclusion_keys)
                    insert_audit_trail(users_id, object_type_id, ref, diff)

                    return result
                else:
                    # Execute the wrapped function
                    result = func(*args, **kwargs)
                    return result
            except Exception as e:
                raise Exception(e)
        return wrapper

    return decorator

import json
from ..utils import db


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

import sqlalchemy as sa
from .connection import db_conn_str


def prepare_sp(sp: str, params: list):
    param_placeholders = ", ".join(["?"]*len(params))
    sql = f"exec {sp} {param_placeholders}"
    return sql


def execute_sp(sp, params: list):
    try:
        sql = prepare_sp(sp, params)
        engine = sa.create_engine(db_conn_str(), fast_executemany=True, echo=False)
        with engine.raw_connection().cursor() as cursor:
            results = cursor.execute(sql, params).fetchone()

            if results:
                return next((_ for _ in results), None)
            else:
                return None

    except Exception as e:
        raise Exception(e)


# def get_data_from_db(sp, params: list):
#     try:
#         sql = prepare_sp(sp, params)
#         engine = sa.create_engine(db_conn_str(), fast_executemany=True, echo=False)
#         with engine.raw_connection().cursor() as cursor:
#             results = cursor.execute(sql, params).fetchone()
#             if results:
#                 return next((_ for _ in results), None)
#             else:
#                 return None
#     except Exception as e:
#         raise Exception(e)

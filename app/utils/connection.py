from flask import current_app
import urllib


def db_conn_str():
    params = urllib.parse.quote_plus(f"DRIVER={current_app.config['DB_DRIVER']};"
                                     f"SERVER={current_app.config['DB_SERVER_KONO']};"
                                     f"DATABASE={current_app.config['DB_DBNAME_KONO']};"
                                     f"UID={current_app.config['DB_USER_KONO']};"
                                     f"PWD={current_app.config['DB_PWD_KONO']};")
    return "mssql+pyodbc:///?odbc_connect={}".format(params)

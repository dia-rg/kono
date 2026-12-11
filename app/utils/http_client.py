import requests

from ..errors.exceptions import ApiError


def handle_external_api_error(error):

    if isinstance(error, requests.exceptions.Timeout):
        raise ApiError(
            code="EXTERNAL_API_TIMEOUT",
            message="The external API request timed out",
            status_code=504
        )

    if isinstance(error, requests.exceptions.ConnectionError):
        raise ApiError(
            code="EXTERNAL_API_UNAVAILABLE",
            message="Unable to connect to the external API",
            status_code=503
        )

    if isinstance(error, requests.exceptions.HTTPError):
        response = error.response

        external_status = (
            response.status_code
            if response is not None
            else None
        )

        try:
            error_data = response.json() if response is not None else {}
        except (ValueError, AttributeError):
            error_data = {}

        message = (
                error_data.get("message")
                or error_data.get("error_description")
                or error_data.get("error")
                or error_data.get("detail")
                or error_data.get("title")
                or (response.text if response is not None else None)
                or str(error)
        )

        error_code = (
                error_data.get("code")
                or error_data.get("error_code")
                or "EXTERNAL_API_ERROR"
        )

        raise ApiError(
            code=str(error_code),
            message=str(message),
            status_code=502,
            details={"external_status_code": external_status}
        ) from error

    if isinstance(error, ValueError):
        raise ApiError(
            code="EXTERNAL_API_INVALID_RESPONSE",
            message="The external API returned an invalid response",
            status_code=502
        )

    raise ApiError(
        code="EXTERNAL_API_ERROR",
        message="An error occurred while calling the external API",
        status_code=502
    )


def external_request(
    method,
    url,
    headers=None,
    params=None,
    json=None,
    timeout=30
):

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            json=json,
            timeout=timeout
        )

        response.raise_for_status()

        return response.json()

    except Exception as error:
        handle_external_api_error(error)

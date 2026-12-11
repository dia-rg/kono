from app.utils.twilio_client import twilio_client


LOOKUP_FIELDS = ",".join([
    "line_type_intelligence",
    "line_status",
    "reassigned_number",
    "sms_pumping_risk",
    "sim_swap",
])


def lookup_phone(phone_number):
    """
    Retrieve phone intelligence from Twilio Lookup.

    Returns a dictionary containing the signals we care about.
    """

    result = (
        twilio_client
        .lookups
        .v2
        .phone_numbers(phone_number)
        .fetch(fields=LOOKUP_FIELDS)
    )

    return result


def evaluate_phone_risk(phone_number):
    """
    Evaluate whether a phone number is acceptable
    for Kono phone verification.

    Returns:
        {
            "allowed": bool,
            "risk_level": "LOW" | "HIGH" | "UNKNOWN",
            "reason": str | None,
            "details": {...}
        }
    """

    result = lookup_phone(phone_number)

    details = {
        "valid": result.valid,
        "line_type": None,
        "carrier": None,
        "line_status": None,
        "sim_swap": None,
        "reassigned": None,
        "sms_pumping_risk": None,
    }

    # --------------------------------
    # Basic phone validation
    # --------------------------------

    if not result.valid:

        return {
            "allowed": False,
            "risk_level": "HIGH",
            "reason": "INVALID_PHONE_NUMBER",
            "details": details
        }

    # --------------------------------
    # Line Type
    # --------------------------------

    if result.line_type_intelligence:

        details["line_type"] = (
            result.line_type_intelligence.type
        )

        details["carrier"] = (
            result.line_type_intelligence.carrier_name
        )

        # Kono should use a real mobile number
        if details["line_type"] != "mobile":

            return {
                "allowed": False,
                "risk_level": "HIGH",
                "reason": "NON_MOBILE_NUMBER",
                "details": details
            }

    # --------------------------------
    # Line Status
    # --------------------------------

    if result.line_status:

        details["line_status"] = (
            result.line_status.status
        )

    # --------------------------------
    # SIM Swap
    # --------------------------------

    if result.sim_swap:

        last_sim_swap = result.sim_swap.last_sim_swap

        if last_sim_swap:

            details["sim_swap"] = (
                last_sim_swap.swapped_in_period
            )

            if last_sim_swap.swapped_in_period:

                return {
                    "allowed": False,
                    "risk_level": "HIGH",
                    "reason": "RECENT_SIM_SWAP",
                    "details": details
                }

    # --------------------------------
    # Reassigned Number
    # --------------------------------

    if result.reassigned_number:

        details["reassigned"] = (
            result.reassigned_number.is_number_reassigned
        )

        if details["reassigned"] == "yes":

            return {
                "allowed": False,
                "risk_level": "HIGH",
                "reason": "REASSIGNED_PHONE_NUMBER",
                "details": details
            }

    # --------------------------------
    # SMS Pumping Risk
    # --------------------------------

    if result.sms_pumping_risk:

        details["sms_pumping_risk"] = (
            result.sms_pumping_risk
        )

    # --------------------------------
    # Everything passed
    # --------------------------------

    return {
        "allowed": True,
        "risk_level": "LOW",
        "reason": None,
        "details": details
    }

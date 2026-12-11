from twilio.rest import Client
import os
from dotenv import load_dotenv


load_dotenv()


twilio_client = Client(
    os.getenv("TWILIO_ACCOUNT_SID"),
    os.getenv("TWILIO_AUTH_TOKEN")
)

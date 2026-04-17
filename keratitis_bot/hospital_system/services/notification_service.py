from config.whatsapp_settings import WHATSAPP_SENDER


def send_whatsapp_notification(phone_number, ml_result):
    """
    Sends AI screening summary to patient
    """

    message = f"""
🏥 Eye Care Update

Your eye screening report is ready.

Result: {ml_result['prediction'].upper()}
Risk Level: {ml_result['risk']}
Confidence: {ml_result['confidence']*100:.2f}%

⚠️ This is a preliminary AI screening, not a diagnosis.
Please consult your doctor for confirmation.
"""

    # Placeholder for WhatsApp API
    print(f"[WHATSAPP → {phone_number}]")
    print(message)

    # In real deployment:
    # call WhatsApp Cloud API / Twilio API here

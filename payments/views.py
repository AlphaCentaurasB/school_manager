import json
import base64
import requests
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

from .models import MpesaPayment

# --------------------------------------------------------------------
# ACCESS TOKEN
# --------------------------------------------------------------------
def get_access_token():
    consumer_key = settings.MPESA_CONSUMER_KEY
    consumer_secret = settings.MPESA_CONSUMER_SECRET

    token_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    response = requests.get(token_url, auth=(consumer_key, consumer_secret))
    token = response.json().get("access_token")
    return token

# --------------------------------------------------------------------
# PLACEHOLDER FUNCTIONS (we replace these next)
# --------------------------------------------------------------------
def initiate_stk_push(request):
    amount = request.GET.get("amount", "1")
    phone = request.GET.get("phone", "254708374149")  # Sandbox test number

    shortcode = settings.MPESA_SHORTCODE
    passkey = settings.MPESA_PASSKEY
    callback_url = request.build_absolute_uri("/payments/stk/callback/")

    # Timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    # Password
    raw_password = shortcode + passkey + timestamp
    password = base64.b64encode(raw_password.encode()).decode()

    # Access token
    access_token = get_access_token()
    headers = {"Authorization": f"Bearer {access_token}"}

    # STK URL
    stk_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone,
        "PartyB": shortcode,
        "PhoneNumber": phone,
        "CallBackURL": callback_url,
        "AccountReference": "School Fees",
        "TransactionDesc": "Fee Payment",
    }

    response = requests.post(stk_url, json=payload, headers=headers)
    data = response.json()

    # Save transaction in DB
    MpesaPayment.objects.create(
        phone=phone,
        amount=amount,
        checkout_request_id=data.get("CheckoutRequestID", ""),
        merchant_request_id=data.get("MerchantRequestID", ""),
        status="Pending",
    )

    return JsonResponse(data)


@csrf_exempt
def stk_callback(request):
    return JsonResponse({"message": "Callback placeholder"})

def register_c2b_urls(request):
    return JsonResponse({"message": "Register placeholder"})

@csrf_exempt
def c2b_validate(request):
    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

@csrf_exempt
def c2b_confirm(request):
    return JsonResponse({"ResultCode": 0, "ResultDesc": "Received"})

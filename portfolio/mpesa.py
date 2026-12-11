import base64
import json
import re
import time
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from django.conf import settings


class MpesaError(Exception):
    pass


_token = {"value": "", "expires_at": 0}


def configured():
    mpesa = settings.MPESA
    return bool(mpesa["consumer_key"] and mpesa["consumer_secret"] and mpesa["passkey"] and mpesa["shortcode"])


def normalize_msisdn(phone):
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    if len(digits) == 12 and digits.startswith("254"):
        return digits
    raise MpesaError("Enter a Safaricom number as 07XXXXXXXX or 2547XXXXXXXX.")


def callback_url_for(request):
    configured_url = settings.MPESA["callback_url"].strip()
    if configured_url:
        return configured_url
    absolute = request.build_absolute_uri("/payments/mpesa/callback/")
    if absolute.startswith("https://"):
        return absolute
    return "https://example.com/payments/mpesa/callback/"


def stk_push(*, phone, amount, reference, callback_url):
    if amount < 1:
        raise MpesaError("The order total must be at least KSh 1.")
    timestamp, password = _password()
    shortcode = settings.MPESA["shortcode"]
    payload = _post(
        "/mpesa/stkpush/v1/processrequest",
        {
            "BusinessShortCode": shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone,
            "PartyB": shortcode,
            "PhoneNumber": phone,
            "CallBackURL": callback_url,
            "AccountReference": reference[:12],
            "TransactionDesc": "Glomora",
        },
    )
    if str(payload.get("ResponseCode", "")) != "0":
        raise MpesaError(payload.get("errorMessage") or payload.get("ResponseDescription") or "M-Pesa did not accept the payment request.")
    return payload


def query_stk(checkout_request_id):
    timestamp, password = _password()
    return _post(
        "/mpesa/stkpushquery/v1/query",
        {
            "BusinessShortCode": settings.MPESA["shortcode"],
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id,
        },
    )


def result_from_payload(payload):
    if not isinstance(payload, dict):
        return None, "", ""
    callback = payload.get("Body", {}).get("stkCallback")
    if isinstance(callback, dict):
        receipt = ""
        for item in callback.get("CallbackMetadata", {}).get("Item", []):
            if item.get("Name") == "MpesaReceiptNumber":
                receipt = str(item.get("Value", ""))
        return callback.get("ResultCode"), callback.get("ResultDesc", ""), receipt
    error_code = str(payload.get("errorCode", ""))
    if error_code.startswith("500.001"):
        return None, payload.get("errorMessage", ""), ""
    if "ResultCode" not in payload:
        return None, payload.get("ResponseDescription", ""), ""
    return payload.get("ResultCode"), payload.get("ResultDesc", ""), ""


def record_result(order, code, description, receipt=""):
    if code is None or order.payment_status == order.PaymentStatus.PAID:
        return order
    if str(code) == "0":
        order.payment_status = order.PaymentStatus.PAID
        order.status = order.Status.PAID
        if receipt:
            order.mpesa_receipt = receipt[:32]
    else:
        order.payment_status = order.PaymentStatus.FAILED
        order.status = order.Status.CHECKOUT_STARTED
    order.mpesa_result_desc = (description or "")[:255]
    order.save(update_fields=[
        "payment_status", "status", "mpesa_receipt", "mpesa_result_desc",
    ])
    return order


def _password():
    timestamp = datetime.now(ZoneInfo("Africa/Nairobi")).strftime("%Y%m%d%H%M%S")
    raw = f"{settings.MPESA['shortcode']}{settings.MPESA['passkey']}{timestamp}"
    password = base64.b64encode(raw.encode()).decode()
    return timestamp, password


def _access_token():
    now = time.time()
    if _token["value"] and _token["expires_at"] > now + 30:
        return _token["value"]
    key = settings.MPESA["consumer_key"]
    secret = settings.MPESA["consumer_secret"]
    basic = base64.b64encode(f"{key}:{secret}".encode()).decode()
    payload = _open(
        f"{settings.MPESA['base_url']}/oauth/v1/generate?grant_type=client_credentials",
        headers={"Authorization": f"Basic {basic}"},
    )
    token = payload.get("access_token", "")
    if not token:
        raise MpesaError("M-Pesa did not return an access token.")
    _token["value"] = token
    _token["expires_at"] = now + int(payload.get("expires_in", 3599))
    return token


def _post(path, body):
    return _open(
        f"{settings.MPESA['base_url']}{path}",
        data=body,
        headers={
            "Authorization": f"Bearer {_access_token()}",
            "Content-Type": "application/json",
        },
    )


def _open(url, *, data=None, headers=None):
    encoded = None if data is None else json.dumps(data).encode()
    request = Request(url, data=encoded, headers=headers or {}, method="POST" if data is not None else "GET")
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode() or "{}")
    except HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        try:
            payload = json.loads(detail)
        except json.JSONDecodeError:
            payload = {}
        message = payload.get("errorMessage") or payload.get("error_description") or detail or "M-Pesa request failed."
        raise MpesaError(message) from exc
    except URLError as exc:
        raise MpesaError("Could not reach M-Pesa. Check the internet connection and try again.") from exc
    except json.JSONDecodeError as exc:
        raise MpesaError("M-Pesa returned a response that could not be read.") from exc

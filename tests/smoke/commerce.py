#!/usr/bin/env python3
"""Exercise the running Compose stack, including compensation and Kafka consumers."""
import json
import os
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = os.getenv("API_URL", "http://localhost:8080").rstrip("/")


def request(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data is not None else None
    req = Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=20) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print(f"PASS: {message}", flush=True)


def eventually(description, probe, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if probe():
                print(f"PASS: {description}", flush=True)
                return
        except (URLError, TimeoutError, ValueError):
            pass
        time.sleep(2)
    raise AssertionError(f"Timed out: {description}")


def main():
    status, products = request("GET", "/api/catalog/products")
    check(status == 200 and products, "catalog is available")
    product = next(item for item in products if item["sku"] == "KEYBOARD-001")
    sku = product["sku"]

    def stock():
        status, items = request("GET", "/api/inventory")
        check(status == 200, "inventory is available")
        return next(item for item in items if item["sku"] == sku)

    initial = stock()
    email = f"ci-{uuid.uuid4().hex}@example.com"
    status, auth = request("POST", "/api/auth/register", {
        "email": email, "password": "ComposeDemo123!", "name": "CI Shopper"
    })
    check(status in (200, 201) and auth.get("accessToken"), "shopper can register")
    token = auth["accessToken"]
    status, login = request("POST", "/api/auth/login", {
        "email": email, "password": "ComposeDemo123!"
    })
    check(status in (200, 201) and login.get("accessToken"), "shopper can log in")
    status, _ = request("GET", "/api/orders")
    check(status == 401, "orders require authentication")
    payload = {"items": [{"sku": sku, "quantity": 1, "unitPrice": product["price"]}],
               "paymentMethod": "demo-card"}
    status, order = request("POST", "/api/orders", payload, token)
    check(status in (200, 201) and order["status"] == "CONFIRMED", "checkout confirms")
    order_id = order["id"]
    payment_id = order["paymentId"]
    reserved = stock()
    check(reserved["available"] == initial["available"] - 1, "checkout reserves one item")
    status, payment = request("GET", f"/api/payments/payments/{payment_id}")
    check(status == 200 and payment["status"] == "CAPTURED", "payment is captured")

    status, other = request("POST", "/api/auth/register", {
        "email": f"other-{uuid.uuid4().hex}@example.com",
        "password": "ComposeDemo123!", "name": "Other Shopper"
    })
    check(status in (200, 201) and other.get("accessToken"), "second shopper can register")
    status, _ = request("GET", f"/api/orders/{order_id}", token=other["accessToken"])
    check(status == 404, "another shopper cannot read the order")

    def notified():
        status, deliveries = request("GET", "/api/notifications/deliveries")
        return status == 200 and any(
            item["recipient"] == email and item["subject"] == "Order confirmed"
            for item in deliveries
        )

    eventually("Kafka delivers the order confirmation", notified)

    def recorded():
        status, events = request("GET", "/api/analytics/events")
        return status == 200 and any(
            item["type"] == "order.confirmed" and item["data"].get("id") == order_id
            for item in events
        )

    eventually("analytics consumes the confirmed order", recorded)

    def captured_event():
        status, events = request("GET", "/api/analytics/events")
        return status == 200 and any(
            item["type"] == "payment.captured" and item["data"].get("orderId") == order_id
            for item in events
        )

    eventually("payment publishes a captured event through Kafka", captured_event)
    status, cancelled = request("POST", f"/api/orders/{order_id}/cancel", {}, token)
    check(status in (200, 201) and cancelled["status"] == "CANCELLED", "order cancels")
    status, payment = request("GET", f"/api/payments/payments/{payment_id}")
    check(status == 200 and payment["status"] == "REFUNDED", "cancellation refunds payment")
    check(stock()["available"] == initial["available"], "cancellation releases inventory")
    payload["paymentMethod"] = "decline"
    status, _ = request("POST", "/api/orders", payload, token)
    check(status == 502, "declined payment fails checkout")
    status, orders = request("GET", "/api/orders", token=token)
    check(status == 200 and any(item["status"] == "FAILED" for item in orders),
          "failed checkout remains visible in order history")
    check(stock()["available"] == initial["available"], "decline releases inventory")
    print("Commerce integration checks passed.", flush=True)


if __name__ == "__main__":
    main()

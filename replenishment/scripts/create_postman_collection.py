import json
from pathlib import Path


requests = [
    ("Health Check", "GET", "/", 200, None),
    ("Dashboard", "GET", "/api/v1/dashboard", 200, None),
    ("Products", "GET", "/api/v1/products", 200, None),
    ("Stores", "GET", "/api/v1/stores", 200, None),
    ("Sales", "GET", "/api/v1/sales", 200, None),
    ("Forecasts", "GET",
     "/api/v1/forecasts?sku_id=P001&store_id=S001",
     200, None),
    ("Forecast Explanations", "GET",
     "/api/v1/forecasts?sku_id=P001&store_id=S001"
     "&include_explanations=true", 200, None),
    ("Category Accuracy", "GET",
     "/api/v1/accuracy?category=Snacks", 200, None),
    ("Holdout Accuracy", "GET",
     "/api/v1/accuracy/holdout", 200, None),
    ("Forecast Comparison", "GET",
     "/api/v1/forecasts/comparison?sku_id=P001&store_id=S001",
     200, None),
    ("Pending Recommendations", "GET",
     "/api/v1/recommendations?status=pending", 200, None),
    ("Inventory", "GET", "/api/v1/inventory", 200, None),
    ("Purchase Orders", "GET", "/api/v1/orders", 200, None),
    ("Approvals", "GET", "/api/v1/approvals", 200, None),
    ("Invalid Forecast Horizon", "POST",
     "/api/v1/forecasts/runs", 400, {"horizon_weeks": 0}),
    ("Missing Forecast Parameters", "GET",
     "/api/v1/forecasts", 400, None),
    ("Invalid Order Status", "GET",
     "/api/v1/orders?status=invalid", 400, None),
    ("Missing Recommendation ID", "POST",
     "/api/v1/orders", 400, {}),
    ("Missing Accuracy Category", "GET",
     "/api/v1/accuracy", 400, None),
    ("Missing Sales File", "POST",
     "/api/v1/sales/import", 400, None)
]

collection = {
    "info": {
        "name": "Sprint 3 Backend Verification",
        "schema": (
            "https://schema.getpostman.com/"
            "json/collection/v2.1.0/collection.json"
        )
    },
    "variable": [
        {
            "key": "base_url",
            "value": "http://127.0.0.1:5000"
        }
    ],
    "item": []
}

for name, method, path, status, body in requests:

    request = {
        "method": method,
        "header": [],
        "url": "{{base_url}}" + path
    }

    if body is not None:

        request["header"].append({
            "key": "Content-Type",
            "value": "application/json"
        })

        request["body"] = {
            "mode": "raw",
            "raw": json.dumps(body)
        }

    collection["item"].append({
        "name": name,
        "request": request,
        "event": [{
            "listen": "test",
            "script": {
                "type": "text/javascript",
                "exec": [
                    f'pm.test("Status is {status}", function () {{',
                    f"    pm.response.to.have.status({status});",
                    "});",
                    'pm.test("Valid JSON response", function () {',
                    "    pm.response.json();",
                    "});"
                ]
            }
        }]
    })

output = Path(
    "postman/Sprint3_Backend.postman_collection.json"
)

output.parent.mkdir(exist_ok=True)

output.write_text(
    json.dumps(collection, indent=4),
    encoding="utf-8"
)

print("Collection created:", output)
print("Requests:", len(requests))
print("Assertions:", len(requests) * 2)
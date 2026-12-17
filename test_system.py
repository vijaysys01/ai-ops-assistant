import requests

BASE_URL = "http://127.0.0.1:8000"


def test_health_check():
    res = requests.get(f"{BASE_URL}/", timeout=5)
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    print("PASS: GET / (Health check online)")


def test_analyze_ticket():
    payload = {
        "complaint_text": "Our enterprise payment gateway is completely down and blocking checkouts!"
    }
    res = requests.post(f"{BASE_URL}/analyze-ticket", json=payload, timeout=30)
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    data = res.json()

    for key in ["ticket_id", "summary", "urgency", "department", "requires_immediate_escalation", "status"]:
        assert key in data, f"Missing key '{key}' in response"

    print(f"PASS: POST /analyze-ticket (Created Ticket #{data['ticket_id']}, Urgency: {data['urgency']})")
    return data["ticket_id"]


def test_get_tickets():
    res = requests.get(f"{BASE_URL}/tickets", timeout=10)
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    data = res.json()
    assert "tickets" in data and isinstance(data["tickets"], list)
    print(f"PASS: GET /tickets ({len(data['tickets'])} total tickets in SQLite)")


def test_ask_policy_valid():
    payload = {"question": "What is our refund policy?"}
    res = requests.post(f"{BASE_URL}/ask-policy", json=payload, timeout=30)
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    answer = res.json().get("answer", "")
    assert len(answer) > 0, "Empty answer returned"
    print("PASS: POST /ask-policy (Valid policy question answered)")


def test_ask_policy_guardrail():
    payload = {"question": "When did GTA 6 release?"}
    res = requests.post(f"{BASE_URL}/ask-policy", json=payload, timeout=30)
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    answer = res.json().get("answer", "")
    assert "could not find" in answer.lower(), f"Guardrail failed! Got: {answer}"
    print("PASS: POST /ask-policy (Anti-hallucination guardrail worked)")


def test_invalid_ticket_404():
    res = requests.patch(f"{BASE_URL}/tickets/99999", json={"status": "Resolved"}, timeout=10)
    assert res.status_code == 404, f"Expected 404 for fake ticket ID, got {res.status_code}"
    print("PASS: PATCH /tickets/99999 (Safely returned 404)")


if __name__ == "__main__":
    print("Running AI Business Operations Assistant system tests...\n")
    test_health_check()
    test_analyze_ticket()
    test_get_tickets()
    test_ask_policy_valid()
    test_ask_policy_guardrail()
    test_invalid_ticket_404()
    print("\nAll 6 checks passed!")
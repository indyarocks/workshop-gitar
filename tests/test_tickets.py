from helpers import ALICE, BOB, held_tickets, scan


def test_buyer_holds_the_tickets_they_bought(client, alice_order):
    tickets = held_tickets(client, ALICE)
    assert sorted(t["id"] for t in tickets) == sorted(alice_order["ticket_ids"])
    assert all(t["ticket_url"] == "https://boxoffice.example/t/" + t["qr_token"] for t in tickets)


def test_other_customers_do_not_see_them(client, alice_order):
    assert held_tickets(client, BOB) == []


def test_transfer_changes_holder_and_invalidates_the_old_qr_code(client, alice_order):
    ticket = held_tickets(client, ALICE)[0]

    resp = client.post(
        f"/me/tickets/{ticket['id']}/transfer",
        json={"recipient_email": "bob@example.com"},
        headers=ALICE,
    )

    assert resp.status_code == 200
    transferred = resp.get_json()
    assert transferred["qr_token"] != ticket["qr_token"]
    assert held_tickets(client, ALICE)[0]["id"] != ticket["id"]
    assert held_tickets(client, BOB) == [transferred]
    assert scan(client, ticket["qr_token"]).status_code == 404


def test_only_the_current_holder_can_transfer_a_ticket(client, alice_order):
    ticket = held_tickets(client, ALICE)[0]

    resp = client.post(
        f"/me/tickets/{ticket['id']}/transfer",
        json={"recipient_email": "bob@example.com"},
        headers=BOB,
    )

    assert resp.status_code == 404


def test_transfer_requires_a_recipient_email(client, alice_order):
    ticket = held_tickets(client, ALICE)[0]

    resp = client.post(f"/me/tickets/{ticket['id']}/transfer", json={}, headers=ALICE)

    assert resp.status_code == 400
    assert resp.get_json() == {"error": "recipient_email must be a non-empty email address"}


def test_transfer_rejects_an_invalid_recipient_email(client, alice_order):
    ticket = held_tickets(client, ALICE)[0]

    resp = client.post(
        f"/me/tickets/{ticket['id']}/transfer",
        json={"recipient_email": "not-an-email"},
        headers=ALICE,
    )

    assert resp.status_code == 400


def test_cannot_transfer_a_checked_in_ticket(client, alice_order):
    ticket = held_tickets(client, ALICE)[0]
    assert scan(client, ticket["qr_token"]).status_code == 200

    resp = client.post(
        f"/me/tickets/{ticket['id']}/transfer",
        json={"recipient_email": "bob@example.com"},
        headers=ALICE,
    )

    assert resp.status_code == 409
    assert resp.get_json() == {"error": "ticket already checked in"}


def test_cannot_transfer_after_event_starts(client, clock, alice_order):
    ticket = held_tickets(client, ALICE)[0]
    clock.advance(days=40)

    resp = client.post(
        f"/me/tickets/{ticket['id']}/transfer",
        json={"recipient_email": "bob@example.com"},
        headers=ALICE,
    )

    assert resp.status_code == 409
    assert resp.get_json() == {"error": "event has already started"}


def test_cannot_transfer_a_void_ticket(client, alice_order):
    ticket = held_tickets(client, ALICE)[0]
    client.post(f"/orders/{alice_order['id']}/cancel", headers=ALICE)

    resp = client.post(
        f"/me/tickets/{ticket['id']}/transfer",
        json={"recipient_email": "bob@example.com"},
        headers=ALICE,
    )

    assert resp.status_code == 409
    assert resp.get_json() == {"error": "ticket is void"}

from flask import Blueprint, g, request

from boxoffice import tickets
from boxoffice.api import now, store
from boxoffice.auth import require_customer
from boxoffice.models import TICKET_PAGE_URL, Ticket

bp = Blueprint("tickets", __name__)


def ticket_json(ticket: Ticket) -> dict:
    return {
        "id": ticket.id,
        "event_id": ticket.event_id,
        "status": ticket.status,
        "checked_in": ticket.checked_in_at is not None,
        "qr_token": ticket.qr_token,
        "ticket_url": TICKET_PAGE_URL + ticket.qr_token,
    }


@bp.get("/me/tickets")
@require_customer
def my_tickets():
    return {"tickets": [ticket_json(t) for t in store().tickets_held_by(g.principal.email)]}


@bp.post("/me/tickets/<ticket_id>/transfer")
@require_customer
def transfer_ticket(ticket_id: str):
    body = request.get_json(silent=True)
    recipient_email = body.get("recipient_email") if isinstance(body, dict) else None
    if not isinstance(recipient_email, str):
        raise tickets.TicketTransferError("recipient_email must be a non-empty email address", 400)
    recipient_email = recipient_email.strip()
    parts = recipient_email.split("@")
    if len(parts) != 2 or not all(parts) or any(char.isspace() for char in recipient_email):
        raise tickets.TicketTransferError("recipient_email must be a non-empty email address", 400)
    ticket = tickets.transfer(store(), ticket_id, g.principal.email, recipient_email, now())
    return ticket_json(ticket)

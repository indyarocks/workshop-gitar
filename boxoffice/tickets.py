from datetime import datetime

from boxoffice.errors import BoxofficeError
from boxoffice.models import Store, Ticket, new_qr_token


class TicketTransferError(BoxofficeError):
    pass


def transfer(
    store: Store, ticket_id: str, current_holder_email: str, recipient_email: str, now: datetime
) -> Ticket:
    """Transfer a ticket to another holder and invalidate its previous QR code."""
    ticket = store.tickets.get(ticket_id)
    if ticket is None or ticket.holder_email != current_holder_email:
        raise TicketTransferError("ticket not found", 404)
    if ticket.status != "valid":
        raise TicketTransferError("ticket is void", 409)
    if ticket.checked_in_at is not None:
        raise TicketTransferError("ticket already checked in", 409)
    if now >= store.events[ticket.event_id].starts_at:
        raise TicketTransferError("event has already started", 409)

    ticket.holder_email = recipient_email
    ticket.qr_token = new_qr_token()
    return ticket

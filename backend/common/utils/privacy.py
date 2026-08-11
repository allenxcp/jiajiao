"""Privacy masking utilities."""
import re


def mask_phone(phone: str) -> str:
    if phone and len(phone) == 11:
        return phone[:3] + '****' + phone[-4:]
    return phone or ''


def mask_email(email: str) -> str:
    if email and '@' in email:
        name, domain = email.split('@')
        return name[0] + '***@' + domain
    return email or ''


def mask_id_card(id_card: str) -> str:
    if id_card and len(id_card) >= 15:
        return id_card[:3] + '***********' + id_card[-4:]
    return id_card or ''

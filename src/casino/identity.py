"""casino's message identity. The install creates it; casino's messages are sent as it.

The identity is ``casino:message``, created through bbsengine6's ensure_app_identity: a namespaced member row, so no player
can claim it and the message rate-limit foreign key accepts it.
"""

APP = "casino"


def ensure_casino_identity(args, **kwargs) -> str:
    """Create casino's message identity if it is missing. Idempotent. Returns the moniker."""
    from bbsengine6.member import lib as member_lib

    return member_lib.ensure_app_identity(args, APP, **kwargs)

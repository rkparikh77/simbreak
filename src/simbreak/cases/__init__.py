from . import chaos, contact, smooth

CASES = {c.name: c for c in smooth.CASES + contact.CASES + chaos.CASES}

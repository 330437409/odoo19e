from . import rules
try:
    from . import models
except ImportError:
    # Odoo not available (e.g. standalone test mode)
    pass

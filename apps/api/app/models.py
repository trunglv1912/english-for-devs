from app.core.db import Base
from app.modules.account import models as account
from app.modules.auth import models as auth
from app.modules.content import models as content
from app.modules.emails import models as emails

MODULES = (account, auth, content, emails)
metadata = Base.metadata

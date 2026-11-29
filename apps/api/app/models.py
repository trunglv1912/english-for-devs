from app.core.db import Base
from app.modules.account import models as account
from app.modules.auth import models as auth
from app.modules.content import models as content
from app.modules.emails import models as emails
from app.modules.phrases import models as phrases
from app.modules.practice import models as practice
from app.modules.study import models as study
from app.modules.tenses import models as tenses

MODULES = (account, auth, content, emails, study, phrases, practice, tenses)
metadata = Base.metadata

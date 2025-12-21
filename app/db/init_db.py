import time
from sqlalchemy.exc import OperationalError
from .postgres import engine, Base
from .models import Ticket


def init_db():
    for i in range(5):
        try:
            Base.metadata.create_all(bind=engine)
            print("Database initialized")
            return
        except OperationalError:
            print("Database not ready, retrying...")
            time.sleep(2)

    raise RuntimeError("Database not available")

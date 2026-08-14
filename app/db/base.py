from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


import app.models.user    
import app.models.product  
import app.models.order    
import app.models.customer
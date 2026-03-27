from sqlalchemy import Column, String, Float, DateTime
from sqlalchemy.orm import declarative_base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class Produce(Base):
    __tablename__ = 'produce'
    produce_id = Column(String, primary_key=True)
    farmer_name = Column(String)
    crop_name = Column(String)
    quantity = Column(Float)
    price = Column(Float)
    registration_date = Column(DateTime)
    crop_date = Column(DateTime)
    status_history = Column(String)  # store JSON string of status updates
    qr_code_data = Column(String)

# Initialize DB
engine = create_engine('sqlite:///src/supplychain.db')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

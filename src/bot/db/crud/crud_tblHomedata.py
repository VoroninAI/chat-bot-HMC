from sqlalchemy.orm import Session
from datetime import datetime
from ..models.tblHomedata import tblHomedata


class CRUD_tblHomedata:
    def __init__(self, model):
        self.model = model


    def add(self, 
            session: Session,
            tag: str,
            id_user: int,
            street: str, 
            building: str, 
            apartment: int,
            entrance: int = None,
            floor: int = None) -> None:

        with session.begin() as db:
            new_row = self.model(tag = tag, 
                                id_user = id_user,
                                street = street,
                                building = building, 
                                apartment = apartment,
                                entrance = entrance,
                                floor = floor)
            db.add(new_row)


tbl_homedata = CRUD_tblHomedata(tblHomedata)
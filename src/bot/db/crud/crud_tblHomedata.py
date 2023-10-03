from sqlalchemy.orm import Session
from datetime import datetime
from ..models.tblHomedata import tblHomedata


class CRUD_tblHomedata:
    def __init__(self, model):
        self.model = model

    def get_addresses_for_user(self, session: Session, id_user: int) -> list:
        with session.begin() as db:
            addresses = db.query(tblHomedata) \
                .filter_by(id_user=id_user) \
                .all()
            address_list = []
            for address in addresses:
                address_dict = {
                    'home_id': address.id_homedata,
                    'street': address.street,
                    'building': address.building,
                    'apartment': address.apartment,
                    'entrance': address.entrance,
                    'floor': address.floor
                }
                address_list.append(address_dict)
            return address_list


tbl_homedata = CRUD_tblHomedata(tblHomedata)
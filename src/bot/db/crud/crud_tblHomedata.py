from sqlalchemy.orm import Session
from ..models.tblHomedata import tblHomedata
from sqlalchemy.orm import scoped_session


class CRUD_tblHomedata:
    def __init__(self, model):
        self.model = model


    def exists(self, session: Session, id_user: int, id_homedata: int) -> bool:
        with session.begin() as db:
            q = db.query(self.model.id_user) \
                  .filter_by(id_user = id_user,
                             id_homedata = id_homedata) \
                  .first()
        return q is not None


    def address_exists(self, 
                       session: Session, 
                       city: str,
                       street: str, 
                       building: str,
                       apartment: str,
                       entrance: str,
                       floor: str,
                       id_user: int) -> bool:

        with session.begin() as db:
            q = db.query(self.model.id_homedata) \
                  .filter_by(city      = city, 
                             street    = street, 
                             building  = building, 
                             apartment = apartment,
                             entrance  = entrance, 
                             floor     = floor,
                             id_user   = id_user) \
                  .first()

        if q is None:
            return None

        return q.id_homedata


    def is_address_active(self, 
                          session: Session,
                          id_homedata: int,
                          id_user: int) -> bool:

        with session.begin() as db:
            q = db.query(self.model.is_active) \
                  .filter_by(id_homedata = id_homedata,
                             id_user = id_user) \
                  .first()

            if q is None:
                return False

            return q.is_active

    def user_address_exists(self, 
                        session: Session, 
                        city: str,
                        street: str, 
                        building: str,
                        apartment: str,
                        entrance: str,
                        floor: str,
                        id_user: int) -> bool:
        with session.begin() as db:
            q = db.query(self.model.id_homedata) \
                .filter_by(city      = city, 
                            street    = street, 
                            building  = building, 
                            apartment = apartment,
                            entrance  = entrance, 
                            floor     = floor,
                            id_user   = id_user) \
                .first()

        if q is None:
            return False

        return True
    
    def add(self, 
            session: Session,
            tag: str,
            id_user: int,
            city: str,
            street: str, 
            building: str, 
            apartment: int,
            entrance: int = None,
            floor: int = None) -> None:

        if self.user_address_exists(session, city, street, building, 
                               apartment, entrance, floor, id_user):
            return

        with session.begin() as db:
            new_row = self.model(tag      = tag, 
                                is_active = True,
                                id_user   = id_user,
                                city      = city,
                                street    = street,
                                building  = building, 
                                apartment = apartment,
                                entrance  = entrance,
                                floor     = floor)
            db.add(new_row)


    def add_dict(self, session: Session, id_user: int, address: dict) -> None:

        entrance = None
        if 'entrance' in address.keys():
            entrance = address['entrance']
        
        floor = None
        if 'floor' in address.keys():
            floor = address['floor']

        id_homedata = self.address_exists(session, address['city'], address['street'],
                                   address['building'], address['apartment'], 
                                   entrance, floor, id_user)

        if not id_homedata is None:
            if not self.is_address_active(session, id_homedata, id_user):
                self.update_field(session, id_homedata, id_user, 'is_active', True)
                return id_homedata
            return id_homedata

        new_row = self.model(tag           = None,
                            is_active      = address['is_active'],
                            id_house       = address['id_house'],
                            id_premise     = address['id_premise'],
                            is_residential = address['is_residential'],
                            id_user        = id_user,
                            city           = address['city'],
                            street         = address['street'],
                            building       = address['building'], 
                            apartment      = address['apartment'],
                            entrance       = entrance,
                            floor          = floor)

        session = scoped_session(session)
        session.add(new_row)
        session.commit()
        session.flush()
        session.refresh(new_row)
        session.close()

        return new_row.id_homedata


    def get_addresses_for_user(self, session: Session, id_user: int) -> list:
        with session.begin() as db:
            addresses = db.query(tblHomedata) \
                          .filter_by(id_user   = id_user, 
                                     is_active = True) \
                          .all()

            address_list = []
            for address in addresses:
                address_dict = {
                    'id_homedata': address.id_homedata,
                    'city':        address.city,
                    'street':      address.street,
                    'building':    address.building,
                    'apartment':   address.apartment,
                    'entrance':    address.entrance,
                    'floor':       address.floor
                }
                address_list.append(address_dict)
            return address_list
    
    def get_house_premise_ids(
            self,
            session: Session,
            id_user: int,
            homeinfo: dict[str, str]
            ) -> tuple[int, int, bool]:
        with session.begin() as db:
            info = db.query(tblHomedata
                    ).filter_by(
                        id_user=id_user, **homeinfo
                    ).first()
            
            return info.id_house, info.id_premise, info.is_residential            

    def get_addresses(self, session: Session, street: str, building: str, apartment: str, city: str = None) -> list:
        with session.begin() as db:
            if city is None:
                address = db.query(tblHomedata) \
                            .filter_by(street    = street, 
                                       building  = building,
                                       apartment = apartment) \
                            .first()
            else:
                address = db.query(tblHomedata) \
                    .filter_by(street    = street, 
                               building  = building,
                               apartment = apartment,
                               city      = city) \
                    .first()

            if address is None:
                return None

            address_dict = {
                'id_homedata':    address.id_homedata,
                'id_premise':     address.id_premise,
                'is_residential': address.is_residential,
                'id_homedata':    address.id_homedata,
                'city':           address.city,
                'street':         address.street,
                'building':       address.building,
                'apartment':      address.apartment,
                'entrance':       address.entrance,
                'floor':          address.floor
            }

            return address_dict


    def get_addresses_1(self, session: Session, city: str, street: str, building: str, apartment: str, entrance: str = None, floor: str = None) -> list:
        with session.begin() as db:
            addresse = db.query(tblHomedata) \
                         .filter_by(is_active = True,
                                    city = city,
                                    street = street,
                                    building = building,
                                    apartment = apartment).first()
                                    # entrance = entrance,
                                    # floor = floor) \
                        #  

            if addresse is None:
                return None
        
            addr = {
                        'id_house' : addresse.id_house,
                        'id_premise' : addresse.id_premise,
                        'is_residential' : addresse.is_residential,
                    }
            return addr


    def delete_address_by_id(self, session: Session, id_homedata: int) -> bool:
        with session.begin() as db:
            address = db.query(tblHomedata).filter_by(id_homedata=id_homedata).first()
            if address:
                db.delete(address)
                return True
            else:
                return False


    def deactivate_addr_by_id(self, session: Session, id_addr: int) -> None:
        with session.begin() as db:
            address = db.query(tblHomedata).get(id_addr)
            if address:
                address.is_active = False


    def update_field(self, session: Session, id_homedata: int, id_user: int, field_name: str, content: str) -> None:
        is_homedata_exists = self.exists(session, id_user, id_homedata)
        print(is_homedata_exists)

        if not is_homedata_exists:
            with session.begin() as db:
                new_row = self.model(id_user=id_user, is_active=True)
                db.add(new_row)
        print(id_user, id_homedata)
        with session.begin() as db:
                print(db.query(self.model).filter(id_user == id_user, id_homedata == id_homedata))
                db.query(self.model) \
                .filter(id_user == id_user,
                        id_homedata == id_homedata) \
                .update({field_name: content})


tbl_homedata = CRUD_tblHomedata(tblHomedata)
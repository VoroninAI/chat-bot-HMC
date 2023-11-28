from sqlalchemy.orm import Session
from datetime import datetime
from ..models.tblCounterdata import tblCounterdata


class CRUD_tblCounterdata:
    def __init__(self, model):
        self.model = model

    def get_counters_by_home_id(self, session: Session, id_homedata: int) -> list:
        with session.begin() as db:
            counters = db.query(tblCounterdata) \
                .filter_by(id_homedata=id_homedata) \
                .all()
            counter_list = []
            for counter in counters:
                counter_dict = {
                    'id_counterdata': counter.id_counterdata,
                    'counter_type': counter.counter_type,
                    'location': counter.location
                }
                counter_list.append(counter_dict)
            return counter_list


    def add(self, 
            session: Session,
            meter: dict) -> None:

        with session.begin() as db:
            new_row = self.model(id_homedata = meter['id_homedata'], 
                                id_meter = meter['id_meter'],
                                counter_type = meter['counter_type'],
                                type_description = meter['type_description'],
                                name = meter['name'], 
                                location = meter['location'])
            db.add(new_row)
            session.flush()
            session.refresh(new_row)
            return new_row.id_counterdata


tbl_counterdata = CRUD_tblCounterdata(tblCounterdata)
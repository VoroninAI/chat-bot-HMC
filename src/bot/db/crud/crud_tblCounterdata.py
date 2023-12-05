from sqlalchemy.orm import Session
from datetime import datetime
from typing import Any
from sqlalchemy.orm import scoped_session
from ..models.tblCounterdata import tblCounterdata

class CRUD_tblCounterdata:
    def __init__(self, model):
        self.model = model

    def add_by_dict(self, session: Session, id_homedata: int, data: dict) -> list[tuple[int, str]]:
        map_id_values = []
        for meter in data['meters']:
            new_row = self.model(
                id_homedata=id_homedata,
                id_meter=meter['meterId'],
                counter_type=meter['type'],
                type_description=meter['typeDescription'],
                name=meter['name'],
                location=meter['location']
            )

            session = scoped_session(session)
            session.add(new_row)
            session.commit()
            session.flush()
            session.refresh(new_row)
            session.close()
            map_id_values.append([new_row.id_counterdata, meter['values']])

        return map_id_values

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
        
    def get_counter_by_id(self, session: Session, id_counter: int) -> tuple:
        with session.begin() as db:
            counter = db.query(tblCounterdata)\
                .filter_by(id_counterdata=id_counter)\
                .first()
            
            return counter.id_counterdata


tbl_counterdata = CRUD_tblCounterdata(tblCounterdata)
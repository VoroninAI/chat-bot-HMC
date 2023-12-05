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
        
    def get_counter_by_id(self, session: Session, id_counter: int) -> tuple:
        with session.begin() as db:
            counter = db.query(tblCounterdata
                        ).filter_by(
                            id_counterdata=id_counter
                        ).first()
            
            return counter.id_counterdata


tbl_counterdata = CRUD_tblCounterdata(tblCounterdata)
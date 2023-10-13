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
                    'counter_id': counter.id_counterdata,
                    'type': counter.counter_type,
                    'place': counter.counter_place
                }
                counter_list.append(counter_dict)
            return counter_list


tbl_counterdata = CRUD_tblCounterdata(tblCounterdata)
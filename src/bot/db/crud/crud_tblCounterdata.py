from sqlalchemy.orm import Session
from datetime import datetime
from typing import Any
from sqlalchemy.orm import scoped_session
from ..models.tblCounterdata import tblCounterdata

class CRUD_tblCounterdata:
    def __init__(self, model):
        self.model = model

    def exists(
            self, 
            session: Session, 
            id_homedata: int, 
            id_meter: int, 
            counter_type,
            type_description,
            name,
            location
        ) -> bool:

        with session.begin() as db:
            q = db.query(self.model.id_counterdata) \
                  .filter_by(
                    id_homedata      = id_homedata,
                    id_meter         = id_meter,
                    counter_type     = counter_type,
                    type_description = type_description,
                    name             = name,
                    location         = location
                  )\
                  .first()
        
        if q is None:
            return None

        return q.id_counterdata

    def add_by_dict(self, session: Session, id_homedata: int, data: list) -> list[int]:
        ids = []
        for meter in data:
            id_counterdata = self.exists(
                session, 
                id_homedata, 
                meter['meterId'],
                meter['type'], 
                meter['typeDescription'],
                meter['name'], 
                meter['location']
            )
            if id_counterdata is not None:
                continue 
            
            with session.begin() as db:
                new_row = self.model(
                    id_homedata      = id_homedata,
                    id_meter         = meter['meterId'],
                    counter_type     = meter['type'],
                    type_description = meter['typeDescription'],
                    name             = meter['name'],
                    location         = meter['location']
                )
                db.add(new_row)

        return ids

    def get_counters_by_home_id(self, session: Session, id_homedata: int) -> list:
        with session.begin() as db:
            counters = db.query(tblCounterdata) \
                .filter_by(id_homedata=id_homedata) \
                .all()

            counter_list = []
            for counter in counters:
                counter_dict = {
                    'id_counterdata':   counter.id_counterdata,
                    'id_meter':         counter.id_meter,
                    'counter_type':     counter.counter_type,
                    'type_description': counter.type_description,
                    'name':             counter.name,
                    'location':         counter.location                   
                }
                counter_list.append(counter_dict)
            return counter_list
        
    def get_counter_by_id(self, session: Session, id_counter: int) -> tuple:
        with session.begin() as db:
            counter = db.query(tblCounterdata)\
                .filter_by(id_counterdata=id_counter)\
                .first()

            return counter.id_counterdata

    def add(self, session: Session, id_homedata: int, meter: dict) -> None:
        id_counterdata = self.exists(
            session, 
            id_homedata, 
            meter['id_meter'], 
            meter['counter_type'], 
            meter['type_description'], 
            meter['name'], 
            meter['location'],
        )

        if id_counterdata is not None:
            return id_counterdata

        new_row = self.model(
            id_homedata      = id_homedata, 
            id_meter         = meter['id_meter'],
            counter_type     = meter['counter_type'],
            type_description = meter['type_description'],
            name             = meter['name'], 
            location         = meter['location']
        )

        session = scoped_session(session)
        session.add(new_row)
        session.commit()
        session.flush()
        session.refresh(new_row)
        session.close()

        return new_row.id_counterdata


tbl_counterdata = CRUD_tblCounterdata(tblCounterdata)
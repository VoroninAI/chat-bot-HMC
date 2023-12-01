from sqlalchemy.orm import Session
from datetime import datetime
from ..models.tblCounterdata import tblCounterdata


class CRUD_tblCounterdata:
    def __init__(self, model):
        self.model = model
    
    def exists(self, session: Session, 
               id_homedata: int, 
               id_meter: int, 
               counter_type,
               type_description,
               name,
               location,
               tariff_type,
               previos_value, 
               current_value) -> bool:

        with session.begin() as db:
            q = db.query(self.model.id_counterdata) \
                  .filter_by(id_homedata = id_homedata,
                             id_meter = id_meter,
                             counter_type = counter_type,
                             type_description = type_description,
                             name = name,
                             location = location,
                             tariff_type = tariff_type,
                             previos_value = previos_value,
                             current_value = current_value) \
                  .first()
        return q is not None


    def get_counters(self, session: Session, id_homedata: int) -> list:
        with session.begin() as db:
            counters = db.query(tblCounterdata) \
                .filter_by(id_homedata=id_homedata) \
                .all()

            counter_list = []
            for counter in counters:
                counter_dict = {
                    'id_counterdata': counter.id_counterdata,
                    'id_meter' : counter.id_meter,
                    'counter_type': counter.counter_type,
                    'type_description': counter.type_description,
                    'name': counter.name,
                    'location': counter.location,
                    'tariff_type': counter.tariff_type,
                    'previos_value': counter.previos_value,
                    'current_value': counter.current_value                    
                }
                counter_list.append(counter_dict)
            return counter_list


    def add(self, 
            session: Session,
            id_homedata: int,
            meter: dict) -> None:

        if self.exists(session, id_homedata, meter['id_meter'], meter['counter_type'], 
                       meter['type_description'], meter['name'], meter['location'],
                       meter['tariff_type'], meter['previos_value'], meter['current_value']):
            return

        with session.begin() as db:
            new_row = self.model(id_homedata = id_homedata, 
                                id_meter = meter['id_meter'],
                                counter_type = meter['counter_type'],
                                type_description = meter['type_description'],
                                name = meter['name'], 
                                location = meter['location'],
                                tariff_type = meter['tariff_type'],
                                previos_value = meter['previos_value'],
                                current_value = meter['current_value'])
            db.add(new_row)


tbl_counterdata = CRUD_tblCounterdata(tblCounterdata)
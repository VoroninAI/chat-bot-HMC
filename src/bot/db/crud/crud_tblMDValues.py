from sqlalchemy.orm import Session
from ..models.tblMDValues import tblMDValues
from sqlalchemy.orm import scoped_session


class CRUD_tblMDValues:
    def __init__(self, model):
        self.model = model

    def exists(self, session: Session, id_counterdata: int, tariff_type) -> int:
        with session.begin() as db:
            q = db.query(self.model.id_value) \
                  .filter_by(
                      id_counterdata = id_counterdata, 
                      tariff_type    = tariff_type
                   )\
                  .first()

        if q is None:
            return None

        return q.id_value

    def get_values(self, session: Session, id_counterdata: int) -> tuple:
        with session.begin() as db:
            values = db.query(self.model)\
                       .filter_by(id_counterdata = id_counterdata)\
                       .all()

            values_list = []
            for val in values:
                values_dict = {
                    'id_value':       val.id_value,
                    'id_counterdata': val.id_counterdata,
                    'tariff_type':    val.tariff_type,
                    'previos_value':  val.previos_value,
                    'current_value':  val.current_value,
                }
                values_list.append(values_dict)
            return values_list

    def add(self, session: Session, id_counterdata: int, meter: dict) -> None:
        id_value = self.exists(
            session, 
            id_counterdata, 
            meter['tariff_type']
        )

        if not id_value is None:
            with session.begin() as db:
                db.query(self.model) \
                  .filter_by(
                      id_counterdata = id_counterdata,
                      tariff_type    = meter['tariff_type']
                  ) \
                  .update({
                      'previos_value': meter['previos_value'],
                      'current_value': meter['current_value']
                  })
            return id_value

        new_row = self.model(
            id_counterdata = id_counterdata,
            tariff_type    = meter['tariff_type'],
            previos_value  = meter['previos_value'],
            current_value  = meter['current_value']
        )

        session = scoped_session(session)
        session.add(new_row)
        session.commit()
        session.flush()
        session.refresh(new_row)
        session.close()

        return new_row.id_value


tbl_mdvalues = CRUD_tblMDValues(tblMDValues)
from libs.rk_stub import RK_Pipeline

data = {
    'ticket_id': 'def',
    'request_type': 'addAppeal',
    'request_data': {
        'HouseId' : 12075,
        'PremiseId' : 154407,
        'IsResidental' : True,
        'DeclarantId' : 6,
        'PhoneNumber' : '89006000606',
        'Description' : 'описание',
        'AiDescription' : '',
        'AppealWorkGroupName' : 'Благоустройство',
        'AppealWorkName' : 'Вывоз растительных отходов',
    }
}

rk = RK_Pipeline()

output = rk(data)

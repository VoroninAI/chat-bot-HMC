from db.crud import *
from libs import *
import time


class Bot:
    def __init__(self):
        @bot_config.bot.message_handler(commands=['start'])
        def command_start_handle(message: dict) -> None:
            command_start(message)
        
        @bot_config.bot.message_handler(commands=['about_company'])
        def command_about_company_handle(message: dict) -> None:
            if not tbl_messages.is_recent_message(bot_config.session, message.chat.id):
                tbl_requests.close_requests_with_status(bot_config.session, message.chat.id, 'TIMEOUT')
                start_after_verification_message_object(message, 'Время ожидание превышено. Начало нового диалога.')
                return
            command_about_company(message)

        @bot_config.bot.message_handler(commands=['help'])
        def command_help_handle(message: dict) -> None:

            if not tbl_messages.is_recent_message(bot_config.session, message.chat.id):
                tbl_requests.close_requests_with_status(bot_config.session, message.chat.id, 'TIMEOUT')
                start_after_verification_message_object(message, 'Время ожидание превышено. Начало нового диалога.')
                return
            command_help(message)
        
        @bot_config.bot.message_handler(content_types=['text'])
        def text_message_handeler(message: dict) -> None:

            if not tbl_messages.is_recent_message(bot_config.session, message.chat.id):
                tbl_requests.close_requests_with_status(bot_config.session, message.chat.id, 'TIMEOUT')
                start_after_verification_message_object(message, 'Время ожидание превышено. Начало нового диалога.')
                return
            self.message_handeler(message)

        @bot_config.bot.message_handler(commands=['cancel'])
        def cancel_handle(message: dict) -> None:
            self.cancel_verification_form(message)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('do_choice_') \
                                               or call.data == 'other_addr' or call.data == 'del_addr')
        def choose_address_verification_answer_handler(call)-> None:
            self.choose_address_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('do_del_'))
        def delete_address_verification_answer_handler(call)-> None:
            delete_address_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['cancel_yes','cancel_no'])
        def cancel_verification_answer_handler(call) -> None:
            cancel_verification_answer(call)
        
        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['class_yes','class_no'])
        def class_verification_answer_handler(call) -> None:
            self.class_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('counters_'))
        def counter_verification_answer_handler(call)-> None:
            counters_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['correct_yes','correct_no'])
        def check_request_verification_answer_handler(call) -> None:
            check_request_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['confirm_yes','confirm_no'])
        def request_confirm__verification_answer_handler(call) -> None:
            request_confirm_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('edit_field_'))
        def edit_request_field_verification_answer_handler(call)-> None:
            edit_request_field_verification_answer(call)

        bot_config.bot.polling(none_stop=True, interval=0)


    def message_handeler(self, message: dict) -> None:
        """Обработка сообщений

        Args:
            message (dict): объект сообщения
        """
        print('message_handeler')
        chat_id = message.chat.id
        id_user = message.from_user.id
        message.text = utils.clear_text(message.text)
        utils.add_new_user(id_user, chat_id)
        cur_cnt_buttons_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
        
        # находим состояние, в котором находился диалог ранее
        node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(message.text, chat_id)

        if last_button_id is None:
            last_button_id = bot_config.start_node_id

        parent_node = bot_config.graph.get_node_by_id(last_button_id)

        if not parent_node is None and not parent_node.db_field_name is None:
            tbl_requests.set_fields(bot_config.session, id_user, chat_id, parent_node.db_field_name, message.text)
        # ввод текстового ответа
        if node is None:
            # ввод текста вне сценария по кнопкам
            #if parent_node is None:
            
            self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
            if bot_config.verification_started:
                # print(bot_config.verification_started)
                bot_config.verification_started = False
                return
            # else:
            
            #     node = bot_config.graph.get_child_node(parent_node.id)
        
            # если сообщение - ответ на вопрос из сценария
            if message.text in parent_node.buttons or parent_node.input_type == 'SUBCLASS':
                tbl_requests.subclass_append(bot_config.session, chat_id, message.text)
            
            node = bot_config.graph.get_child_node(last_button_id)

            # пройден последний вопрос в сценарии, переход к следующему
            if parent_node.node_type == Buttons.end_button.value:
                utils.next_sheme(message, parent_node.id)
                return
        
        # если сообщение - ответ на вопрос из сценария
        if message.text in parent_node.buttons or parent_node.input_type == 'SUBCLASS':
            tbl_requests.subclass_append(bot_config.session, chat_id, message.text)
        
        if node.class_name == 'улица':
            choose_address_verification_form(id_user, message, node)
            return

        message_time = utils.message_datatime(message)
        self.button_handler(node, cur_cnt_buttons_on_kb, id_user, message.text, message.id, message_time, chat_id, message)


    def text_handler(self, message, last_button_id, cur_cnt_buttons_on_kb) -> None:
        """Обработка текстовых сообщений. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            last_button_id (int): id последней нажатой кнопки

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        print('-------------------text_handler------------------')
        chat_id = message.chat.id
        id_user = message.from_user.id
        message_text = message.text

        tbl_messages.add(bot_config.session, 
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = last_button_id,
                         time = utils.message_datatime(message))

        neural_handler(message)

        # если было подтверждение класса, переходим в нужное состояние
        if bot_config.verification_started:
            print(bot_config.verification_started)
            # bot_config.verification_started = False
            return

        # находим последнее состояние
        # и переходим в следующее
        child_node = bot_config.graph.get_child_node(last_button_id)
        
        # пришли в терминальную вершину,
        # переход к следующему сценарию
        if child_node is None:
            utils.next_sheme(message, last_button_id)
            return

        # находимся в середине сценария, 
        # продолжаем сценарий по кнопкам
        message_time = utils.message_datatime(message)
        self.button_handler(child_node, cur_cnt_buttons_on_kb, id_user, message_text, message.id, message_time, chat_id, message)


    def button_handler(self, cur_node, cur_cnt_buttons_on_kb, 
                       id_user, message_text, message_id, 
                       message_time, id_chat, message = None) -> None:
        """Обработка кнопок. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            cur_node (Node): вешина (состояние диалога), в котором находимся

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        print('button_handler')
        tbl_messages.add(bot_config.session, 
                            id_chat = id_chat, 
                            tg_id_message = message_id, 
                            message_text = message_text, 
                            last_button_id = cur_node.id,
                            time = message_time)

        # вершина, которая не содержит кнопок, 
        # вместо этого список вопросов
        if cur_node.node_type == 'SKIP':
            print('SKIP')
            # пропускаем эту вершину, переходим к списку вопросов
            cur_node = bot_config.graph.get_child_node(cur_node.id)
            tbl_messages.add(bot_config.session, 
                                id_chat = id_chat, 
                                tg_id_message = message_id, 
                                message_text = message_text, 
                                last_button_id = cur_node.id,
                                time = message_time)
            # TODO: добавить проверку что в реквестах есть все необходимые поля с адресом (адрес уже есть)
        
        if cur_node.class_name == 'Передача показаний':
            # print('Передача показаний')
            tbl_requests.set_class(bot_config.session, id_chat, cur_node.class_number)
            answer = tbl_users.exists(bot_config.session, id_user)
            if answer:
                choose_address_verification_form(id_user, message, cur_node)
                return

        if not cur_node.class_number is None:
            print('запоминаем вершину')
            tbl_requests.set_class(bot_config.session, id_chat, cur_node.class_number)
        
        # пропускаем вопросы, ответы на которые уже в БД
        if cur_node.db_field_name in bot_config.fields_system_names.keys():  
            print('db_node')
            is_node_changed = False
            while not cur_node is None and \
                  cur_node.db_field_name in bot_config.fields_system_names.keys() and\
                  utils.is_field_in_db(id_chat, cur_node.db_field_name):
                
                cur_node = bot_config.graph.get_child_node(cur_node.id)
                is_node_changed = True
            
            if is_node_changed:
                # прошли все сценарии
                if cur_node is None:
                    check_request_verification_form(id_user, id_chat)
                    # TODO: отправка заявки
                    return
                
                self.button_handler(cur_node, cur_cnt_buttons_on_kb, id_user,
                                    message_text, message_id, message_time, id_chat, message)
                return

            print(f'{cur_node.class_name}')
            if cur_node.class_name == 'улица':
                choose_address_verification_form(id_user, message, cur_node)
                return

        # выводим следующий уровень классификации
        buttons = utils.make_buttons(cur_node)

        if cur_cnt_buttons_on_kb != bot_config.INF:
            message_text = cur_node.text
        else:
            # вывод полного списка кнопок
            message_text = Buttons.output_full_list.value
        
        add_return_button = True
        if cur_node.id == bot_config.start_node_id:
            add_return_button = False

        utils.send_message(id_user, message_text, buttons, cur_cnt_buttons_on_kb, add_return_button)


    def check_fields(self, class_, chat_id) -> None:
        # print('check_fields')
        ner_dict = tbl_requests.get_request_by_id_chat(self.session, chat_id)
        class_fields =  self.req_fields[str(class_)]
        all_filds_exists = True
        missing_fields = []

        if ner_dict is None:
            return class_fields
        
        if class_ == 5:
            for i in  class_fields[:-3]:
                if len(ner_dict[i]) < 1 or ner_dict[i] == None:
                    all_filds_exists = False
                    missing_fields.append(i)
            if ner_dict['electricity'] == None  and ner_dict['cold_water'] == None and ner_dict['hot_water'] == None:
                all_filds_exists = False
                missing_fields.append('hot_water')
                missing_fields.append('cold_water')
                missing_fields.append('electricity')
            return all_filds_exists, missing_fields
        
        for i in class_fields:
            if len(ner_dict[i]) < 1 or ner_dict[i] == None:
                all_filds_exists = False
                missing_fields.append(i)

        return all_filds_exists, missing_fields


    def fill_empty_fields(self, _class, message):
        # print('fill_empty_fields')
        empty_fields = self.get_empty_fields(_class, message.chat.id)
        
        if empty_fields is None or len(empty_fields) == 0:
            # TODO: отправка заявки
            ...

        if _class == 5:
            request_fields = tbl_requests.get_request_by_id_chat(bot_config.session, message.chat.id)
            
            if request_fields is None or \
               'counter_type' not in request_fields or \
               request_fields['counter_type'] is None or \
               request_fields['counter_type'] == '':
                node_name = "Передача показаний"
            
            else:
                if request_fields['counter_type'] == 'Электричство':
                    # TODO: отправка заявки
                    ...
                
                if request_fields['counter_type'] == 'Холодная вода':
                    prefix = 'cold'
                elif request_fields['counter_type'] == 'Горячая вода':
                    prefix = 'hot'

                if request_fields['counter_place'] is None:
                    node_name = prefix + '_counter_place'
                elif request_fields['count'] is None:
                    node_name = prefix + '_count'
                else:
                    # TODO: отправка заявки
                    ...
              
                request_fields['counter_type'] 
                node_name = request_fields['counter_type'] 


        # переходим в состояние для заполнения первого поля 
        node_name = self.node_by_field[empty_fields[0]]
        cur_node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(node_name, message.chat.id)
        message_time = utils.message_datatime(message)

        self.button_handler(self, cur_node, cur_cnt_buttons_on_kb, message.from_user.id, 
                            message.text, message.id, message_time, message.chat.id)




    def choose_address_verification_answer(self, call):
        if not hasattr(call, 'data'):
            self.message_handeler(call)

        id_chat = call.message.chat.id
        id_user = call.from_user.id
        message_time = utils.message_datatime(call.message)
        
        address = tbl_homedata.get_addresses_for_user(
                                    bot_config.session, id_chat)
        
        node = bot_config.graph.get_node_by_class_number(5)
        if call.data.startswith('do_choice_'):
            addres_number = call.data.split('_')[2]

            if not addres_number:
                # TODO: как может возникнуть такой вариант?  
                # ХD
                return
            
            message_text = f'вы выбрали адрес {int(addres_number) + 1}'
            
            
            tbl_messages.add(bot_config.session,
                                id_chat = call.message.chat.id,
                                tg_id_message = call.message.message_id, 
                                message_text = message_text,
                                last_button_id = node.id,
                                time = message_time)
            
            utils.send_message(id_chat, message_text, [])
            choosen_address = address[int(addres_number)]

            for field in choosen_address:
                tbl_requests.set_fields(bot_config.session, 
                                        id_chat, 
                                        id_user,
                                        field, 
                                        choosen_address[field])

            counters_verification_form(id_user, choosen_address['home_id'], call.message, node)

        elif call.data =='del_addr':
            delete_address_verification_form(call)

        elif call.data == 'other_addr':
            add_adress(call.from_user.id, call.message.chat.id, call.message.message_id, message_time)



    def class_verification_answer(self, call):
        print('class_verification_answer')
        if not hasattr(call, 'data'):
            if call.text == '/start':
                self.command_start(call)
            else:
                self.message_handeler(call)
            return

        id_chat = call.message.chat.id

        if call.data == 'class_yes':
            # получаем из БД класс для подтверждения
            node_id = tbl_messages.get_last_button_id(bot_config.session, id_chat)
            tbl_requests.set_class(bot_config.session, id_chat, node_id)

            # переходим в нужное состояние
            cur_node = bot_config.graph.get_node_by_id(node_id)
            id_user = tbl_chats.get_user_by_chat_id(bot_config.session, id_chat)
            message_time = utils.message_datatime(call.message)

    # def button_handler(self, cur_node, cur_cnt_buttons_on_kb, 
    #                    id_user, message_text, message_id, 
    #                    message_time, id_chat, message = None) -> None:
            self.button_handler(cur_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD,
                                id_user, cur_node.text, call.message.id, message_time, id_chat, call.message)

        if call.data == 'class_no':
            text = 'Не удалось распознать класс, выберете класс при помощи кнопок'
            start_after_verification(call, text)



bot = Bot()

from db.crud import *
from libs import *
from libs import logger
from telebot import types

class Bot:
    def __init__(self):
        logger.info('Started bot')
        @bot_config.bot.message_handler(commands=['start'])
        def command_start_handle(message: dict) -> None:
            command_start(message)
        
        @bot_config.bot.message_handler(commands=['about_company'])
        def command_about_company_handle(message: dict) -> None:
            command_about_company(message)

        @bot_config.bot.message_handler(commands=['help'])
        def command_help_handle(message: dict) -> None:
            command_help(message)

        @bot_config.bot.message_handler(commands=['cancel'])
        def cancel_handle(message: dict) -> None:
            self.cancel_verification_form(message)

        @bot_config.bot.message_handler(content_types=['text'])
        def text_message_handeler(message: dict) -> None:
            self.message_handeler(message)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('do_choice_') \
                                               or call.data == 'other_addr' or call.data == 'del_addr')
        def choose_address_verification_answer_handler(call)-> None:
            choose_address_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('do_del_'))
        def delete_address_verification_answer_handler(call)-> None:
            delete_address_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['cancel_yes','cancel_no'])
        def cancel_verification_answer_handler(call) -> None:
            self.cancel_verification_answer(call)
        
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

        # while True:
        #     try:
        bot_config.bot.polling(none_stop=True, interval=0)
            # except Exception as e:
            #     logger.critical('Критическая ошибка, рестартую бота')
            #     logger.critical(str(e))

    def message_handeler(self, message: dict) -> None:
        """Обработка текстовых сообщений сообщений

        Args:
            message (dict): объект сообщения
        """
<<<<<<< src/bot/bot.py
        try:
            print('message_handeler')
            if is_timeout_expired(message):
                return
            
            chat_id = message.chat.id
            id_user = message.from_user.id
            message.text = utils.clear_text(message.text)
            utils.add_new_user(id_user, chat_id)
            cur_cnt_buttons_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
            
            # находим состояние, в котором находился диалог ранее
            node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(message.text, chat_id)

            if last_button_id is None:
                last_button_id = bot_config.start_node_id
=======
        print('message_handeler')
        if is_timeout_expired(message):
            return
        chat_id = message.chat.id
        id_user = message.from_user.id
        message.text = utils.clear_text(message.text)
        utils.add_new_user(id_user, chat_id)
        cur_cnt_buttons_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
        
        # находим состояние, в котором находился диалог ранее
        node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(message.text, chat_id)
        
        if last_button_id is None:
            last_button_id = bot_config.start_node_id
>>>>>>> src/bot/bot.py

            parent_node = bot_config.graph.get_node_by_id(last_button_id)

            if not parent_node is None and not parent_node.db_field_name is None:
                tbl_requests.set_fields(bot_config.session, id_user, chat_id, parent_node.db_field_name, message.text)

<<<<<<< src/bot/bot.py
            if parent_node is not None and parent_node.input_type is not None:
                output = utils.validate_input(
                    parent_node.input_type,
                    message.text
                )

                if not output['flag']:
                    utils.send_message(id_user, output['msg'], [])
                
                    # валидация входного текста
                    utils.transition_into_node(
                        parent_node.class_name, 
                        message.from_user.id
                    )
                    return

            # ввод текстового ответа
            if node is None:
                # ввод текста вне сценария по кнопкам
                self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
                # bot_config.verification_started = False

                # если сообщение - ответ на вопрос из сценария
                if message.text in parent_node.buttons or parent_node.input_type == 'SUBCLASS':
                    tbl_requests.subclass_append(bot_config.session, chat_id, message.text)

                elif not bot_config.verification_started and (parent_node.input_type == "BUTTOMS" or parent_node.input_type == "BUTTOM"):
=======
        # ввод текстового ответа
        if node is None:
            status = tbl_chats.get_status(bot_config.session, 
                                message.chat.id)
            if status == 'EDIT_FORM':
                chat_id = message.chat.id
                id_user = message.from_user.id
                message_text = 'Пожалуйста, выберите один из предложенных вариантов.'
                message_time = utils.message_datatime(message)
                tbl_messages.add(bot_config.session, 
                                id_chat = chat_id, 
                                tg_id_message = message.message_id, 
                                message_text = message_text, 
                                last_button_id = last_button_id,
                                time = utils.message_datatime(message))
                
            #     utils.send_message(id_user, message_text, [])
            #     self.button_handler(parent_node, cur_cnt_buttons_on_kb, id_user, message.text, message.id, message_time, chat_id, message)
            #     return
            # # ввод текста вне сценария по кнопкам
            # self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
            # # bot_config.verification_started = False

            # если сообщение - ответ на вопрос из сценария
            if message.text in parent_node.buttons or parent_node.input_type == 'SUBCLASS':
                tbl_requests.subclass_append(bot_config.session, chat_id, message.text)
                # ввод текста вне сценария по кнопкам
                self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
                # bot_config.verification_started = False

            elif not bot_config.verification_started and (parent_node.input_type == "BUTTOMS" or parent_node.input_type == "BUTTOM") and \
                 not message.text in parent_node.buttons and \
                 not (parent_node.class_name == 'start' or parent_node.class_name == 'Отправить заявку о проблеме'):
>>>>>>> src/bot/bot.py
                    chat_id = message.chat.id

                    id_user = message.from_user.id
                    message_text = 'Пожалуйста, выберите один из предложенных вариантов.'
                    message_time = utils.message_datatime(message)
                    tbl_messages.add(bot_config.session, 
                                    id_chat = chat_id, 
                                    tg_id_message = message.message_id, 
                                    message_text = message_text, 
                                    last_button_id = last_button_id,
                                    time = utils.message_datatime(message))
                    
                    
                    utils.send_message(id_user, message_text, [])
                    self.button_handler(parent_node, cur_cnt_buttons_on_kb, id_user, message.text, message.id, message_time, chat_id, message)
                    return
<<<<<<< src/bot/bot.py
                bot_config.verification_started = False
                return
                
                # node = bot_config.graph.get_child_node(last_button_id)
=======
            else:
                # ввод текста вне сценария по кнопкам
                self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
                # bot_config.verification_started = False
            bot_config.verification_started = False
            return
            
            # node = bot_config.graph.get_child_node(last_button_id)

            # # пройден последний вопрос в сценарии, переход к следующему
            # if parent_node.node_type == Buttons.end_button.value:
            #     utils.next_sheme(message, parent_node.id)
            #     return
        
        # если сообщение - ответ на вопрос из сценария
        if message.text in parent_node.buttons or parent_node.input_type == 'SUBCLASS':
            tbl_requests.subclass_append(bot_config.session, chat_id, message.text)
        
        if node.class_name == 'город':
            choose_address_verification_form(id_user, message, node)
            return
>>>>>>> src/bot/bot.py

                # # пройден последний вопрос в сценарии, переход к следующему
                # if parent_node.node_type == Buttons.end_button.value:
                #     utils.next_sheme(message, parent_node.id)
                #     return
            
            # если сообщение - ответ на вопрос из сценария
            if message.text in parent_node.buttons or parent_node.input_type == 'SUBCLASS':
                tbl_requests.subclass_append(bot_config.session, chat_id, message.text)
            
            if node.class_name == 'город':
                choose_address_verification_form(id_user, message, node)
                return

            message_time = utils.message_datatime(message)
            self.button_handler(node, cur_cnt_buttons_on_kb, id_user, message.text, message.id, message_time, chat_id, message)
        except:
            # TODO: поменять текст сообщения
            bot_config.bot.send_message(message.from_user.id, 'Произошла ошибка при работе бота, попробуйте позже')
            raise

    def text_handler(self, message, last_button_id, cur_cnt_buttons_on_kb) -> None:
        """Обработка текстовых сообщений. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            last_button_id (int): id последней нажатой кнопки

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        print('text_handler')
        chat_id = message.chat.id
        id_user = message.from_user.id
        message_text = message.text

        tbl_messages.add(bot_config.session, 
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = last_button_id,
                         time = utils.message_datatime(message))
        
        is_cls_needed = tbl_requests.get_class(bot_config.session, message.chat.id) is None

        if is_cls_needed:
            neural_handler(message)

        # если было подтверждение класса, переходим в нужное состояние
        if bot_config.verification_started:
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
        status = tbl_chats.get_status(bot_config.session, 
                                message.chat.id)

        tbl_messages.add(bot_config.session, 
                            id_chat = id_chat, 
                            tg_id_message = message_id, 
                            message_text = message_text, 
                            last_button_id = cur_node.id,
                            time = message_time)

        # если уже вводили описание заявки, то не запрашиваем его снова        
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        if status != 'EDIT_FORM' and  cur_node.input_type == 'SUBCLASS' and 'text' in request_fields.keys():
            utils.next_sheme(message, cur_node.id)
            return

        # вершина, которая не содержит кнопок, 
        # вместо этого список вопросов
        if cur_node.node_type == 'SKIP':
            # пропускаем эту вершину, переходим к списку вопросов
            cur_node = bot_config.graph.get_child_node(cur_node.id)
            
            tbl_messages.add(bot_config.session, 
                                id_chat = id_chat, 
                                tg_id_message = message_id, 
                                message_text = message_text, 
                                last_button_id = cur_node.id,
                                time = message_time)
            # TODO: добавить проверку что в реквестах есть все необходимые поля с адресом (адрес уже есть)
       
        #мы переотправляем сообщение о адресе если передача показаний
        
        # это условие работает только для класса показаний, 
        # если пользователь вводит текст там, где нужно нажать кнопку
        if cur_node.class_name == Buttons.counters_text.value:
            tbl_requests.set_class(bot_config.session, id_chat, cur_node.class_number)
            answer = tbl_users.exists(bot_config.session, id_user)
            
            if answer:
                choose_address_verification_form(id_user, message, cur_node)
                return
            
        # это условие работает для всех остальных классов, кроме показаний, 
        # если пользователь вводит текст там, где нужно нажать кнопку
        if status == 'EDIT_FORM' and cur_node.class_name != Buttons.counters_text.value:
            answer = tbl_users.exists(bot_config.session, id_user)
            
            if answer:
                choose_address_verification_form(id_user, message, cur_node)
                return
            
        if not cur_node.class_number is None:
            tbl_requests.set_class(bot_config.session, id_chat, cur_node.class_number)
        
        # пропускаем вопросы, ответы на которые уже в БД
        cur_node, is_node_changed = utils.skip_non_empty_fields(cur_node, id_chat)
        
        if is_node_changed:             
            # прошли все сценарии
            if cur_node is None:
                check_request_verification_form(id_user, id_chat, message)
                return
            
            self.button_handler(cur_node, cur_cnt_buttons_on_kb, id_user,
                                message_text, message_id, message_time, id_chat, message)
            return

        if cur_node.class_name == 'город':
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
        print('check_fields')
        ner_dict = tbl_requests.get_fields(self.session, chat_id)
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
        print('fill_empty_fields')
        empty_fields = self.get_empty_fields(_class, message.chat.id)
        
        if empty_fields is None or len(empty_fields) == 0:
            # TODO: отправка заявки
            ...

        if _class == 5:
            request_fields = tbl_requests.get_fields(bot_config.session, message.chat.id)
            
            if request_fields is None or \
               'counter_type' not in request_fields or \
               request_fields['counter_type'] is None or \
               request_fields['counter_type'] == '':
                node_name = Buttons.counters_text.value
            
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

    def class_verification_answer(self, call):
        print('class_verification_answer')
        if not hasattr(call, 'data'):
            if call.text == '/start':
                self.command_start(call)
            else:
                self.message_handeler(call)
            return

        id_chat = call.from_user.id
        call.message.from_user.id = id_chat
        call.message.chat.id = id_chat

        if call.data == 'class_yes':
            # получаем из БД класс для подтверждения
            node_id = tbl_messages.get_last_button_id(bot_config.session, id_chat)
            node = bot_config.graph.get_node_by_id(node_id)
            tbl_requests.set_class(bot_config.session, id_chat, node.class_number)

            # переходим в нужное состояние
            cur_node = bot_config.graph.get_node_by_id(node_id)
            id_user = tbl_chats.get_user_by_chat_id(bot_config.session, id_chat)
            message_time = utils.message_datatime(call.message)

            self.button_handler(cur_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD,
                                id_user, cur_node.text, call.message.id, message_time, id_chat, call.message)

        if call.data == 'class_no':
            text = 'Не удалось распознать класс. Опишите проблему более подробно или выберите класс при помощи кнопок'
            start_after_verification(call, text)


    def cancel_verification_form(self, message) -> None:
        """Вывод формы для подтверждения завершения диалога

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        print('cancel_verification_form')
        id_user = message.from_user.id

        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='cancel_yes'),
            types.InlineKeyboardButton("Нет", callback_data='cancel_no'))
        
        # tbl_chats.set_status(bot_config.session, 
        #                         message.chat.id, 
        #                         'EDIT_FORM')
        bot_config.bot.send_message(message.from_user.id, f'Вы действительно хотите завершить диалог?', reply_markup=markup)

        return bot_config.bot.register_next_step_handler(message, self.cancel_verification_answer)


    def cancel_verification_answer(self, call):
        """Обработка ответа на форму подтверждения завершения диалога

        Args:
            call (dict): объект сообщения, полученный из телеграмма
        """
        print('cancel_verification_answer')
        if not hasattr(call, 'data'):
            if call.text == '/start':
                command_start(call)
            else:
                self.message_handeler(call)
            return
        
        # tbl_chats.set_status(bot_config.session, 
        #                 call.message.chat.id, 
        #                 'SMART_REQUEST')
        
        if call.data == 'cancel_yes':
            tbl_requests.close_requests(bot_config.session, call.message.chat.id, 'TIMEOUT')
            text = 'Диалог завершен.\n\nДля начала нового диалога введите команду /start.'
            bot_config.bot.send_message(call.message.chat.id, text)
            return

        if call.data == 'cancel_no':
            last_button_id = tbl_messages.get_last_button_id(bot_config.session, call.message.chat.id)
            cur_node = bot_config.graph.get_node_by_id(last_button_id)
            buttons = utils.make_buttons(cur_node)
            text = 'Продолжается заполнение заявки. ' + cur_node.text
            utils.send_message(call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
            return

bot = Bot()

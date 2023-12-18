import json
import pprint
import sys
from typing import List

class Node:
    def __init__(
        self,
        id=None,
        text=None,
        buttons=None,
        input_type=None,
        node_type=None,
        class_name=None,
        class_number=None,
        parent_id=None,
        db_field_name=None,
        rk_name=None,
        subclass_name=None
    ):
        self.id = id
        self.text = text
        self.buttons = buttons
        self.input_type = input_type
        self.rk_name = rk_name
        self.node_type = node_type
        self.class_name = class_name
        self.class_number = class_number
        self.db_field_name = db_field_name
        self.subclass_name = subclass_name

        if not parent_id is None:
            self.parent_id = parent_id
        else:
            self.parent_id = -1

    def __repr__(self):
        id = str(self.id) if not self.id is None else 'None'
        class_name = str(self.class_name) if not self.class_name is None else 'None'
        buttons = str(self.buttons) if not self.buttons is None else 'None'
        db_field_name = str(self.db_field_name) if not self.db_field_name is None else 'None'
        class_number = str(self.class_number) if not self.class_number is None else 'None'

        return 'Node(id=' + id + ', class_name=' + class_name + ' buttons=' + buttons + \
               ', db_field_name=' + db_field_name + ', class_number=' + class_number + ')'


class Graph:
    def __init__(self):
        self.lst_nodes = {}
        self.graph = {}
        self.starts_nodes_id = []
        self.last_id = 0
        self.parent_id_for_start = -1
        # позиция текущего сценария в списке сценариев графа

    
    def next_sheme(self, cur_sheme_in_graph):
        if cur_sheme_in_graph >= len(self.starts_nodes_id):
            return None

        new_start_node_id = self.starts_nodes_id[cur_sheme_in_graph]
        new_start_node = self.get_node_by_id(new_start_node_id)
        return new_start_node


    def get_node_by_id(self, id: int) -> Node:
        if id not in self.lst_nodes.keys():
            raise IndexError
        return self.lst_nodes[id]


    def get_node_by_class_number(self, class_number) -> Node:
        for _, node in self.lst_nodes.items():
            if not node.class_number is None and \
                node.class_number == class_number:
                return node


    def get_node_by_name(self, class_name) -> Node:
        for _, node in self.lst_nodes.items():
            if not node.class_name is None and \
                node.class_name == class_name:
                return node


    def get_child_node(self, id: int) -> Node:
        if id not in self.graph.keys():
            return None

        if self.graph[id] is None or len(self.graph[id]) == 0:
            return None

        child_id = self.graph[id][0]
        return self.get_node_by_id(child_id)


    def get_parent_path(self, id: int) -> list[Node]:
        if id not in self.lst_nodes.keys():
            return None
        
        parent_path = []
        child_node = self.get_node_by_id(id)

        while child_node.parent_id != self.parent_id_for_start:
            parent_path.append(child_node)
            child_node = self.get_node_by_id(child_node.parent_id)

        parent_path.append(child_node)
        return parent_path


    def add_node(self, node, start_node=False):
        if node.id in self.lst_nodes.keys():
            raise IndexError
        
        # запоминаем начала новых сценариев
        if start_node:
            self.starts_nodes_id.append(node.id)

        self.lst_nodes[node.id] = node

        if not node.parent_id in self.graph.keys():
            self.graph[node.parent_id] = [node.id]
        else:
            self.graph[node.parent_id].append(node.id)
        

    def make_buttons(self, content):
        buttons = None

        if type(content) is list:
            buttons = content
        elif type(content) is dict:
            buttons = list(content.keys())
        
        return buttons


    def create_node(self, text: str, parent_id: int, name: str, 
                    node_type: str, buttons: List[str] = None, 
                    input_type: str = None, class_number: int = None, 
                    db_field_name: str = None, rk_name: str = None, 
                    subclass_name: str = None):
        
        node = Node(self.last_id, text, buttons, input_type, node_type,
                        name, class_number, parent_id, db_field_name, rk_name, subclass_name)
        
        self.last_id += 1
        return node


    def skip_node_handler(self, node, content):
        parent_id = node.id

        for q_class_name, q_content in content.items():
            db_field_name = self.get_content_by_key(q_content, 'db_field_name')
            buttons = self.get_content_by_key(q_content, 'buttons')
            if buttons is None:
                buttons = []

            rk_name = None
            if 'rk_name' in q_content and q_content['rk_name'] is not None:
                rk_name = q_content['rk_name']
            
            subclass_name = None
            if 'subclass_name' in q_content and q_content['subclass_name'] is not None:
                subclass_name = q_content['subclass_name']
            
            class_number = None
            if 'class_number' in q_content and q_content['class_number'] is not None:
                class_number = q_content['class_number']

            cur_node = self.create_node(q_content['text'], parent_id, q_class_name, 
                                        q_content['node_type'], buttons, 
                                        db_field_name = db_field_name, 
                                        input_type = q_content['input_type'],
                                        class_number = class_number,
                                        rk_name = rk_name,
                                        subclass_name = subclass_name)
            self.add_node(cur_node, False)
            parent_id = cur_node.id


    def get_content_by_key(self, content, key):
        if key not in content.keys():
            return None
        return content[key]


    def dfs(self, node, buttons_content):
        if node.node_type == 'SKIP':
            self.skip_node_handler(node, buttons_content)
            return
        # обходим все кнопки в текущем уровне
        for name, content in buttons_content.items():           
            # если текущая вершина объединяет 
            # несколько вопросов одного уровня
            if content['node_type'] == 'SKIP':
                
                rk_name = None
                if 'rk_name' in content and content['rk_name'] is not None:
                    rk_name = content['rk_name']
                
                subclass_name = None
                if 'subclass_name' in content and content['subclass_name'] is not None:
                    subclass_name = content['subclass_name']
                
                class_number = None
                if 'class_number' in content and content['class_number'] is not None:
                    class_number = content['class_number']

                cur_node = self.create_node(content['text'], node.id, name, content['node_type'], 
                                            [], class_number=class_number, rk_name = rk_name, subclass_name = subclass_name) 
                self.add_node(cur_node, False)
                self.dfs(cur_node, content['buttons'])
                continue
                # self.skip_node_handler(node, buttons_content)
            else:
                class_number = self.get_content_by_key(content, 'class_number')
                db_field_name = self.get_content_by_key(content, 'db_field_name')

                buttons = self.make_buttons(content['buttons'])

                rk_name = None
                if 'rk_name' in content and content['rk_name'] is not None:
                    rk_name = content['rk_name']
                
                subclass_name = None
                if 'subclass_name' in content and content['subclass_name'] is not None:
                    subclass_name = content['subclass_name']

                cur_node = self.create_node(content['text'], node.id, name, content['node_type'],
                                            buttons, content['input_type'], class_number, 
                                            db_field_name = db_field_name, rk_name = rk_name, 
                                            subclass_name = subclass_name)

            # добавляем вершину в граф
            self.add_node(cur_node, False)

            # если содержит только один вопрос на уровне
            if cur_node.node_type != 'SKIP':
                # терминальная вершина
                if cur_node.node_type != 'END':
                    self.dfs(cur_node, content['buttons'])
                else:
                    for tmp_node in content['buttons']:
                        if type(tmp_node) is dict:
                            self.dfs(tmp_node, content['buttons'])
            # если содержит только несколько вопросов на уровне
            else:
                self.dfs(cur_node, content['buttons'])


    def make_graph(self, config_path):
        with open(config_path, encoding="utf-8") as f:
            sheme = json.load(f)

        start_key = list(sheme.keys())[0]
        json_dct = sheme[start_key]
        
        if 'buttons' in json_dct.keys() and \
            json_dct['node_type'] != 'SKIP':
            buttons = json_dct['buttons']
        else:
            buttons = None

        button_text = self.get_content_by_key(json_dct, 'text')
        button_input_type = self.get_content_by_key(json_dct, 'input_type')
        db_field_name = self.get_content_by_key(json_dct, 'db_field_name')

        rk_name = None
        if 'rk_name' in json_dct and json_dct['rk_name'] is not None:
            rk_name = json_dct['rk_name']
        
        subclass_name = None
        if 'subclass_name' in json_dct and json_dct['subclass_name'] is not None:
            subclass_name = json_dct['subclass_name']

        class_number = None
        if 'class_number' in json_dct and json_dct['class_number'] is not None:
            class_number = json_dct['class_number']
    
        node = self.create_node(button_text, self.parent_id_for_start, 
                                start_key, json_dct['node_type'], buttons, 
                                button_input_type, class_number = class_number,
                                db_field_name = db_field_name, rk_name = rk_name,
                                subclass_name = subclass_name)

        self.add_node(node, True)
        self.dfs(node, json_dct['buttons'])


    def make_graph_by_configs(self, configs_paths: List[str]):
        for path in configs_paths:
            self.make_graph(path)


# graph = Graph()
# graph.make_graph_by_configs(["../../configs/classifier.json", "../../configs/personal_data.json", "../../configs/address.json"])

# pprint.pprint(graph.graph)
# pprint.pprint(graph.lst_nodes)

# print(graph.starts_nodes_id)

# pprint.pprint(graph.get_parent_path(66))
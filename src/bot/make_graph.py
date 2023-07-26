import json
import pprint

CONFIG_PATH = "configs/classifier.json"

class Node:
    def __init__(
        self,
        id=None,
        text=None,
        buttons=None,
        input_tupe=None,
        node_type=None,
        class_name=None,
        parent_id=None,
    ):
        self.id = id
        self.text = text
        self.buttons = buttons
        self.input_tupe = input_tupe
        self.node_type = node_type
        self.class_name = class_name

        if not parent_id is None:
            self.parent_id = parent_id
        else:
            self.parent_id = -1

    def __repr__(self):
        id = str(self.id) if not self.id is None else 'None'
        class_name = str(self.class_name) if not self.class_name is None else 'None'
        buttons = str(self.buttons) if not self.buttons is None else 'None'
        return 'Node(id=' + id + ', class_name=' + class_name + ' buttons=' + buttons + ')'


class Graph:
    def __init__(self):
        self.lst_nodes = {}
        self.graph = {}
        self.starts_nodes_id = []
        self.last_id = 0
        self.parent_id_for_start = -1
        # позиция текущего сценария в списке сценариев графа
        self.cur_sheme_in_graph = 0

    
    def next_sheme(self):
        self.cur_sheme_in_graph += 1

        if self.cur_sheme_in_graph >= len(self.starts_nodes_id):
            raise IndexError
        
        new_start_node_id = self.starts_nodes_id[self.cur_sheme_in_graph]
        new_start_node = self.get_node_by_id(new_start_node_id)
        return new_start_node


    def get_node_by_id(self, id: int) -> Node:
        if id not in self.lst_nodes.keys():
            raise IndexError
        return self.lst_nodes[id]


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
                    node_type: str, buttons: list[str] = None, input_type: str = None):
        
        node = Node(self.last_id, text, buttons, input_type, node_type,
                        name, parent_id)
        
        self.last_id += 1
        return node


    def dfs(self, node, buttons_content):
        # print('\ndfs', f'{node.class_name=}', f'{node.id=}\n')
        # pprint.pprint(graph)

        # обходим все кнопки в текущем уровне
        for name, content in buttons_content.items():
            print('dfs buttons names', name)
            print('dfs buttons context', content)
            
            # если текущая вершина объединяет 
            # несколько вопросов одного уровня
            if content['node_type'] == 'SKIP':
                if 'buttons' in content:
                    buttons = self.make_buttons(content['buttons'])
                    print(node.text, buttons)
                    cur_node = self.create_node(node.text, node.id, name, content['node_type'], buttons) 
                else:    
                    cur_node = self.create_node(node.text, node.id, name, content['node_type']) 
            else:
                buttons = self.make_buttons(content['buttons'])
                cur_node = self.create_node(content['text'], node.id, name, content['node_type'],
                                            buttons, content['input_type']) 
            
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

        if 'text' in json_dct.keys():
            button_text = json_dct['text']
        else:
            button_text = None

        if 'input_type' in json_dct.keys():
            button_input_type = json_dct['input_type']
        else:
            button_input_type = None

        # создаем стартовую вершину для сценария
        node = self.create_node(button_text, self.parent_id_for_start, start_key, json_dct['node_type'], buttons, button_input_type)

        self.add_node(node, True)
        self.dfs(node, json_dct['buttons'])


    def make_graph_by_configs(self, configs_paths: list[str]):  
        # для каждого сценария строим граф      
        for path in configs_paths:
            self.make_graph(path)



graph = Graph()
graph.make_graph_by_configs(["configs/classifier.json", "configs/personal_data.json"])

# pprint.pprint(graph.graph)
# pprint.pprint(graph.lst_nodes)
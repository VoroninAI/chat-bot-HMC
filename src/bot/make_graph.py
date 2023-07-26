import json
import copy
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

    def get_node_by_id(self, id: int) -> Node:
        if id in lst_nodes.keys():
            return lst_nodes[id]
        else:
            raise IndexError


def make_buttons(content):
    buttons = None

    if type(content) is list:
        buttons = content
    elif type(content) is dict:
        buttons = list(content.keys())
    
    return buttons


def dfs(node, graph, lst_nodes, id, buttons_content):
    # print('\ndfs', f'{node.class_name=}', f'{node.id=}\n')
    # pprint.pprint(graph)

    # обходим все кнопки в текущем уровне
    for name, content in buttons_content.items():
        # print('dfs buttons names', name)
        
        # если текущая вершина объединяет 
        # несколько вопросов одного уровня
        if content['node_type'] == 'SKIP':
            cur_node = Node(id=id, 
                            text=node.text,
                            parent_id=node.id, 
                            class_name=name, 
                            node_type=content['node_type']) 
        else:
            buttons = make_buttons(content['buttons'])
            cur_node = Node(id, content['text'], buttons, content['input_type'], 
                            content['node_type'], name, node.id) 
        
        # добавляем вершину в граф
        lst_nodes[cur_node.id] = cur_node
        id += 1
        if not node.id in graph.keys():
            graph[node.id] = [cur_node.id]
        else:
            graph[node.id].append(cur_node.id)

        # если содержит только один вопрос на уровне
        if cur_node.node_type != 'SKIP':
            # терминальная вершина
            if cur_node.node_type != 'END':
                graph, lst_nodes, id = dfs(cur_node, graph, lst_nodes, id, content['buttons'])
            else:
                for tmp_node in content['buttons']:
                    if type(tmp_node) is dict:
                        graph, lst_nodes, id = dfs(tmp_node, graph, lst_nodes, id, content['buttons'])
        # если содержит только несколько вопросов на уровне
        else:
            graph, lst_nodes, id = dfs(cur_node, graph, lst_nodes, id, content['buttons'])

    return graph, lst_nodes, id


def make_graph(config_path, id):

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

    node = Node(id, button_text, buttons, 
                button_input_type, json_dct['node_type'], 
                start_key, -1)

    id += 1
    lst_nodes = {
        node.id : node
    }
    graph = {
        node.id : []
    }

    graph, lst_nodes, id = dfs(node, graph, lst_nodes, id, json_dct['buttons'])

    return graph, lst_nodes, id


def join_configs(configs_paths: list[str]):
    graph = Graph()
    main_graph, main_lst_nodes = {}, {}
    id = -1
    
    for path in configs_paths:
        graph, lst_nodes, id = make_graph(path, id + 1)
        main_graph.update(graph)
        main_lst_nodes.update(lst_nodes)

    return main_graph, main_lst_nodes

# graph, lst_nodes = make_graph(CONFIG_PATH, "main_classes")
graph, lst_nodes = join_configs(["configs/classifier.json", "configs/personal_data.json"])
pprint.pprint(graph)
pprint.pprint(lst_nodes)
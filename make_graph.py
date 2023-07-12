import json
import copy
import pprint

CONFIG_PATH = "configs/classifier_old.json"

class Node:
    def __init__(
        self,
        id=None,
        text=None,
        buttoms=None,
        input_tupe=None,
        node_type=None,
        class_name=None,
        parent_id=None,
    ):
        self.id = id
        self.text = text
        self.buttoms = buttoms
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
        buttoms = str(self.buttoms) if not self.buttoms is None else 'None'
        return 'Node(id=' + id + ', class_name=' + class_name + ' buttoms=' + buttoms + ')'


def make_buttoms(content):
    buttoms = None

    if type(content) is list:
        buttoms = content
    elif type(content) is dict:
        buttoms = list(content.keys())
    
    return buttoms


def dfs(node, graph, lst_nodes, id, json_content):
    # print('\ndfs', f'{node.class_name=}', f'{node.id=}\n')
    # pprint.pprint(graph)

    for name, content in json_content.items():
        # print('dfs buttoms names', name)
        
        if content['node_type'] == 'SKIP':
            cur_node = Node(id = id, parent_id = node.id, class_name = name, node_type = content['node_type']) 
        else:
            buttoms = make_buttoms(content['buttoms'])
            cur_node = Node(id, content['text'], buttoms, content['input_type'], 
                            content['node_type'], name, node.id) 
        
        lst_nodes[cur_node.id] = cur_node
        id += 1

        if not node.id in graph.keys():
            graph[node.id] = [cur_node.id]
        else:
            graph[node.id].append(cur_node.id)

        if cur_node.node_type != 'SKIP' and\
            type(content['buttoms']) is dict:
            graph, lst_nodes, id = dfs(cur_node, graph, lst_nodes, id, content['buttoms'])
        
        if cur_node.node_type != 'SKIP' and\
            type(content['buttoms']) is list:
            for tmp_node in content['buttoms']:
                if type(tmp_node) is dict:
                    graph, lst_nodes, id = dfs(tmp_node, graph, lst_nodes, id, content['buttoms'])
    return graph, lst_nodes, id


def make_graph(config_path):

    with open(config_path, encoding="utf-8") as f:
        sheme = json.load(f)

    json_dct = sheme["main_classes"]

    id = 0
    buttoms = make_buttoms(json_dct['buttoms'])
    node = Node(id, json_dct['text'], buttoms, 
                json_dct['input_type'], json_dct['node_type'], 
                'start', -1)

    id += 1
    lst_nodes = {
        node.id : node
    }
    graph = {
        node.id : []
    }

    graph, lst_nodes, _ = dfs(node, graph, lst_nodes, id, json_dct['buttoms'])

    return graph, lst_nodes


graph, lst_nodes = make_graph(CONFIG_PATH)

# pprint.pprint(graph)


# pprint.pprint(lst_nodes)
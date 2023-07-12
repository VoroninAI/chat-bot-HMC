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
        id = str(self.id) if not self.id is None else "None"
        class_name = str(self.class_name) if not self.class_name is None else "None"
        return "Node(id=" + id + ", class_name=" + class_name + ")"


def dfs(node, graph, id):
    # print('dfs', f'{node.class_name=}', f'{node.id=}')

    for name, content in node.buttoms.items():
        # print('dfs buttoms names', name)

        if content["node_type"] == "SKIP":
            cur_node = Node(id=id, parent_id=node.id, class_name=name)

        else:
            cur_node = Node(
                id,
                content["text"],
                content["buttoms"],
                content["input_type"],
                content["node_type"],
                name,
                node.id,
            )

        id += 1

        if not node in graph.keys():
            graph[node] = [cur_node]
        else:
            graph[node].append(cur_node)

        if cur_node.node_type != "SKIP" and type(cur_node.buttoms) is dict:
            graph, id = dfs(cur_node, graph, id)

        if cur_node.node_type != "SKIP" and type(cur_node.buttoms) is list:
            for tmp_node in cur_node.buttoms:
                if type(tmp_node) is dict:
                    graph, id = dfs(tmp_node, graph, id)
    return graph, id


def make_graph(config_path):

    with open(config_path, encoding="utf-8") as f:
        sheme = json.load(f)

    json_dct = sheme["main_classes"]

    id = 0
    node = Node(
        id,
        json_dct["text"],
        json_dct["buttoms"],
        json_dct["input_type"],
        json_dct["node_type"],
        "main_classes",
        -1,
    )

    id += 1
    graph = {node: []}
    graph, _ = dfs(node, graph, id)

    return graph


# graph = make_graph(CONFIG_PATH)

# pprint.pprint(graph)

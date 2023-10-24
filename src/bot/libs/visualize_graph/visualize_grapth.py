import pprint
import networkx as nx
from pyvis.network import Network
from src.make_graph import make_graph


def show_net(graph):
    nt = Network(
        height="900px",
        width="100%",
        bgcolor="#222222",
        font_color="white",
        notebook=True,
    )
    nt.barnes_hut()
    nt.force_atlas_2based(spring_length=5)
    nt.from_nx(graph)
    nt.write_html("test_graph.html")
    return nt


def show_graph(dict_graph):
    net_graph = nx.Graph()

    for parent_node, edges in dict_graph.items():
        parent_text = parent_node.class_name + "\n" + str(parent_node.id)
        net_graph.add_node(parent_node.id, label=parent_text, size=10)

        for cur_node in edges:
            cur_text = cur_node.class_name + "\n" + str(cur_node.id)
            net_graph.add_node(cur_node.id, label=cur_text, size=10)
            net_graph.add_edge(parent_node.id, cur_node.id, physics=True)

    return show_net(net_graph)


graph = make_graph("configs/classifier_old.json")

pprint.pprint(graph)

nt = show_graph(graph)

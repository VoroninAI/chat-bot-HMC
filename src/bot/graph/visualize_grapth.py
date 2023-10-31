import pprint
import networkx as nx
from pyvis.network import Network
from src.make_graph import make_graph


def show_net(graph):
    nt = Network(
        height="900px",
        width="100%",
        bgcolor="#FFFFFF",
        font_color="black",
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
        if not lst_nodes[parent_node].text is None:
            parent_text = lst_nodes[parent_node].class_name + "\n" + str(lst_nodes[parent_node].id) #+ lst_nodes[parent_node].text
        else:
            parent_text = lst_nodes[parent_node].class_name
        net_graph.add_node(parent_node, label=parent_text, size=9, mass=1)

        for cur_node in edges:
            if not lst_nodes[cur_node].text is None:
                cur_text = lst_nodes[cur_node].class_name + "\n" + str(lst_nodes[cur_node].id) # + lst_nodes[cur_node].text
            else:
                cur_text = lst_nodes[cur_node].class_name
            net_graph.add_node(cur_node, label=cur_text, size=9, mass=1)
            net_graph.add_edge(parent_node, cur_node, physics=True)

    return show_net(net_graph)


graph, lst_nodes = make_graph("configs/classifier_old.json")

pprint.pprint(graph)

nt = show_graph(graph)

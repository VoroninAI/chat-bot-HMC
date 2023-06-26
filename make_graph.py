import json
import copy

config_path = 'configs/classifier_old.json'

graph = {}
cnt = 0

# id : node
lst_node = {}


def dfs(node):
    global cnt
    print('dfs', node['class_name'], node['id'])

    for name, content in node['buttoms'].items():
        print('dfs buttoms names', name)
        print('content', content, '\n\n')
        
        if content['node_type'] == 'SKIP':
            cur_node = {
                        'id' : cnt,
                        'node_type' : content['node_type'],
                        'parent' : node['id'],
                        'class_name' : name
                        }
        else:
            cur_node = {
                        'id' : cnt,
                        'text' : content['text'],
                        'buttoms' : content['buttoms'],
                        'input_type' : content['input_type'],
                        'node_type' : content['node_type'],
                        'parent' : node['id'],
                        'class_name' : name
                        }
        
        cur_node = copy.deepcopy(cur_node)
        lst_node[cnt] = cur_node

        if not node['id'] in graph.keys():
            graph[node['id']] = [cnt]
        else:
            graph[node['id']].append(cnt)

        cnt += 1

        print('ok node')

        if cur_node['node_type'] != 'SKIP' and\
            type(cur_node['buttoms']) is dict:
            dfs(cur_node)
        
        if cur_node['node_type'] != 'SKIP' and\
            type(cur_node['buttoms']) is list:
            for tmp_node in cur_node['buttoms']:
                if type(tmp_node) is dict:
                    dfs(tmp_node)


def make_graph(config_path):

    with open(config_path, encoding='utf-8') as f:
        sheme = json.load(f)

    json_dct  = sheme['main_classes']
    
    global cnt
    node = {
        'id' : cnt,
        'text' : json_dct['text'],
        'buttoms' : json_dct['buttoms'],
        'input_type' : json_dct['input_type'],
        'node_type' : json_dct['node_type'],
        'parent' : -1,
        'class_name' : 'main_classes'
    }

    print('make_graph', 'main_classes', cnt)
    lst_node[cnt] = node
    cnt += 1
    dfs(node)


make_graph(config_path)
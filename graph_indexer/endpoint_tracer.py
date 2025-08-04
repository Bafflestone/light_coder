import os
import ast
import networkx as nx
import matplotlib.pyplot as plt

# Path to the folder containing microservice folders
BASE_DIR = "example_app"

G = nx.DiGraph()

# Helper to parse each file
def analyze_file(filepath, service_name):
    with open(filepath, "r") as f:
        source = f.read()

    tree = ast.parse(source)

    current_function = None

    for node in ast.walk(tree):
        # Handle sync and async defs
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            current_function = node.name
            for deco in node.decorator_list:
                if isinstance(deco, ast.Call) and hasattr(deco.func, 'attr'):
                    if deco.args and isinstance(deco.args[0], ast.Constant):
                        route = deco.args[0].value
                        endpoint_node = f"{service_name}:{route}"
                        G.add_node(endpoint_node, type="endpoint")
                        G.add_edge(service_name, endpoint_node, label="exposes")
                        current_function = endpoint_node  # Track this node for linking calls

        # Detect outbound requests
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if hasattr(node.func.value, 'id') and node.func.value.id in ["requests", "httpx"]:
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and "http" in arg.value:
                        try:
                            url = arg.value
                            host_path = url.split("//")[1]
                            parts = host_path.split("/", 1)
                            if len(parts) == 2:
                                host, path = parts
                                target_service = host.replace("-service", "")
                                target_endpoint = f"{target_service}:/{path}"

                                G.add_node(target_endpoint, type="endpoint")
                                if current_function:
                                    G.add_edge(current_function, target_endpoint, label="calls")
                        except Exception as e:
                            print(f"Error parsing URL in {service_name}: {e}")



# Main loop over services
for service_dir in os.listdir(BASE_DIR):
    full_path = os.path.join(BASE_DIR, service_dir)
    if os.path.isdir(full_path):
        G.add_node(service_dir, type="service")
        for root, _, files in os.walk(full_path):
            for file in files:
                if file.endswith(".py"):
                    analyze_file(os.path.join(root, file), service_dir)

# Visualize
pos = nx.spring_layout(G)
node_colors = ["skyblue" if G.nodes[n]['type'] == "service" else "lightgreen" for n in G.nodes()]
labels = {n: n for n in G.nodes()}
edge_labels = {(u, v): d["label"] for u, v, d in G.edges(data=True)}

plt.figure(figsize=(12, 8))
nx.draw(G, pos, with_labels=True, node_color=node_colors, node_size=2000, font_size=10)
nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='red')
plt.title("Microservices Knowledge Graph")
plt.axis("off")
plt.tight_layout()
plt.show()

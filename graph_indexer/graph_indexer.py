import ast
import networkx as nx
import matplotlib.pyplot as plt

# Read the Python file
with open("example.py", "r") as f:
    source = f.read()

# Parse the AST
tree = ast.parse(source)

# Create a directed graph
G = nx.DiGraph()

# Helper to store the current class context
current_class = None

# Walk the AST
for node in ast.walk(tree):
    if isinstance(node, ast.ClassDef):
        G.add_node(node.name, type="class")
        current_class = node.name

    elif isinstance(node, ast.FunctionDef):
        func_name = node.name if current_class is None else f"{current_class}.{node.name}"
        G.add_node(func_name, type="function")
        if current_class:
            G.add_edge(current_class, func_name, label="defines")

    elif isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute):
            called = node.func.attr
            G.add_node(called, type="function")
            G.add_edge("main", called, label="calls")

# Draw the graph
pos = nx.spring_layout(G)
node_labels = {n: n for n in G.nodes()}
edge_labels = {(u, v): d["label"] for u, v, d in G.edges(data=True)}

plt.figure(figsize=(8, 6))
nx.draw(G, pos, with_labels=True, node_color="lightblue", node_size=2000, font_size=10)
nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='red')
plt.title("Code Knowledge Graph")
plt.axis("off")
plt.show()

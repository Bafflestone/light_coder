import os
import ast
import networkx as nx
import matplotlib.pyplot as plt

# ---------- Configuration ----------
BASE_DIR = "example_app"  # Change to your app root
TARGET_LIBS = ["requests", "httpx"]

G = nx.DiGraph()
function_defs = {}
function_to_module = {}
internal_modules = set()

# ---------- Helpers ----------
def get_module_name(filepath):
    rel_path = os.path.relpath(filepath, BASE_DIR)
    no_ext = os.path.splitext(rel_path)[0]
    return no_ext.replace("/", ".").replace("\\", ".")

def make_function_name(module, func):
    return f"{module}.{func}"

# ---------- Step 1: Gather internal module names ----------
for root, _, files in os.walk(BASE_DIR):
    for file in files:
        if file.endswith(".py"):
            mod = get_module_name(os.path.join(root, file))
            short_mod = mod.split(".")[-1]
            internal_modules.add(short_mod)
print(internal_modules)

# ---------- Step 2: Analyze source files ----------
def analyze_file(filepath, service_name):
    with open(filepath, "r") as f:
        source = f.read()

    tree = ast.parse(source)
    module_name = get_module_name(filepath)
    current_function = None
    local_functions = {}
    imported_symbols = {}
    class_instances = {}

    for node in ast.walk(tree):
        # --- Handle imports ---
        if isinstance(node, ast.ImportFrom):
            if node.module:
                top_level = node.module.split('.')[-1] # Last entry matches how this is assigned.
                if top_level in internal_modules:  # internal only
                    print(f"internal module {top_level}")
                    for alias in node.names:
                        print(f"module {node.module}")
                        full_name = f"{node.module}.{alias.name}"
                        imported_symbols[alias.asname or alias.name] = full_name

        # --- Handle function/endpoint definitions ---
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            func_name = make_function_name(module_name, node.name)
            G.add_node(func_name, type="function")
            function_defs[func_name] = node
            function_to_module[func_name] = module_name
            local_functions[node.name] = func_name

            # Check for endpoint decorators
            for deco in node.decorator_list:
                if isinstance(deco, ast.Call) and hasattr(deco.func, 'attr'):
                    if deco.args and isinstance(deco.args[0], ast.Constant):
                        route = deco.args[0].value
                        endpoint = f"{service_name}:{route}"
                        G.add_node(endpoint, type="endpoint")
                        G.add_edge(service_name, endpoint, label="exposes")
                        G.add_edge(endpoint, func_name, label="implements")
                        current_function = func_name

        # --- Handle class instantiations ---
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            if isinstance(node.value.func, ast.Name):
                class_name = node.value.func.id
                if class_name in imported_symbols:
                    origin = imported_symbols[class_name]
                    if origin.split('.')[-2] in internal_modules:
                        for target in node.targets:
                            if isinstance(target, ast.Name):
                                class_instances[target.id] = class_name

        # --- Handle all calls ---
        if isinstance(node, ast.Call):
            # Direct call: go_collect()
            if isinstance(node.func, ast.Name):
                callee = node.func.id
                print(f"callee {callee}")
                print(imported_symbols)

                if callee in local_functions and current_function:
                    G.add_edge(current_function, local_functions[callee], label="calls")

                elif callee in imported_symbols:
                    full_target = imported_symbols[callee]
                    G.add_node(full_target, type="function")
                    G.add_edge(current_function, full_target, label="calls")

            # Method call: c.collect()
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                obj = node.func.value.id
                method = node.func.attr

                print(f"obj {obj}")
                print(class_instances)

                # Match to instance methods
                if obj in class_instances:
                    class_name = class_instances[obj]
                    full_method = f"{class_name}.{method}"
                    if current_function:
                        G.add_node(full_method, type="function")
                        G.add_edge(current_function, full_method, label="calls")

                # mod.func() calls
                mod = node.func.value.id
                print(mod)
                if mod in internal_modules:
                    target = f"{mod}.{method}"
                    if target in function_defs and current_function:
                        G.add_edge(current_function, target, label="calls")

            # External HTTP requests
            if hasattr(node.func, 'value') and hasattr(node.func.value, 'id'):
                if node.func.value.id in TARGET_LIBS:
                    for arg in node.args:
                        if isinstance(arg, ast.Constant) and "http" in arg.value:
                            try:
                                url = arg.value
                                host_path = url.split("//")[1]
                                host, path = host_path.split("/", 1)
                                target_service = host.replace("-service", "")
                                target_endpoint = f"{target_service}:/{path}"
                                G.add_node(target_endpoint, type="endpoint")
                                if current_function:
                                    G.add_edge(current_function, target_endpoint, label="calls")
                            except Exception as e:
                                print(f"URL parsing error in {filepath}: {e}")


# ---------- Step 3: Walk project and analyze ----------
for service_dir in os.listdir(BASE_DIR):
    full_path = os.path.join(BASE_DIR, service_dir)
    if os.path.isdir(full_path):
        G.add_node(service_dir, type="service")
        for root, _, files in os.walk(full_path):
            for file in files:
                if file.endswith(".py"):
                    analyze_file(os.path.join(root, file), service_dir)

# ---------- Step 4: Visualize ----------
pos = nx.spring_layout(G, seed=42)
node_colors = []
for n in G.nodes():
    t = G.nodes[n]['type']
    if t == "service":
        node_colors.append("skyblue")
    elif t == "endpoint":
        node_colors.append("lightgreen")
    elif t == "function":
        node_colors.append("lightcoral")
    else:
        node_colors.append("gray")

labels = {n: n for n in G.nodes()}
edge_labels = {(u, v): d["label"] for u, v, d in G.edges(data=True)}

plt.figure(figsize=(18, 12))
nx.draw(G, pos, with_labels=True, node_color=node_colors, node_size=2200, font_size=8)
nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='red', font_size=7)
plt.title("Final Application Knowledge Graph (Internal Only)")
plt.axis("off")
plt.tight_layout()
plt.show()

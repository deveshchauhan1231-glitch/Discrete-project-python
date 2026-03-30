from __future__ import annotations

import ast
import tkinter as tk
from typing import Iterable, List, Sequence, Set, Tuple
from tkinter import messagebox, scrolledtext

Relation = Set[Tuple[object, object]]


def parse_set_input(raw: str) -> List[object]:
    """Parse a user-supplied finite set while preserving insertion order."""
    try:
        parsed = ast.literal_eval(raw)
    except (SyntaxError, ValueError) as exc:
        raise ValueError("Set input must look like {1, 2, 3} or ['a', 'b', 'c'].") from exc

    if not isinstance(parsed, (set, list, tuple)):
        raise ValueError("Set input must be a set, list, or tuple of elements.")

    ordered: List[object] = []
    seen = set()
    for item in parsed:
        if item not in seen:
            ordered.append(item)
            seen.add(item)
    return ordered


def parse_relation_input(raw: str, elements: Sequence[object]) -> Relation:
    """Parse a relation from pairs and validate it is a subset of A x A."""
    try:
        parsed = ast.literal_eval(raw)
    except (SyntaxError, ValueError) as exc:
        raise ValueError("Relation input must look like {(1, 2), (2, 3)} or [(1, 2), (2, 3)].") from exc

    if not isinstance(parsed, (set, list, tuple)):
        raise ValueError("Relation input must be a set, list, or tuple of ordered pairs.")

    element_set = set(elements)
    relation: Relation = set()

    for pair in parsed:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("Every relation item must be an ordered pair like (a, b).")
        a, b = pair
        if a not in element_set or b not in element_set:
            raise ValueError(f"Pair {(a, b)} is not in A x A.")
        relation.add((a, b))

    return relation


def is_reflexive(elements: Sequence[object], relation: Relation) -> bool:
    return all((x, x) in relation for x in elements)


def is_symmetric(relation: Relation) -> bool:
    return all((b, a) in relation for a, b in relation)


def is_transitive(relation: Relation) -> bool:
    for a, b in relation:
        for c, d in relation:
            if b == c and (a, d) not in relation:
                return False
    return True


def reflexive_closure(elements: Sequence[object], relation: Relation) -> Relation:
    closure = set(relation)
    closure.update((x, x) for x in elements)
    return closure


def symmetric_closure(relation: Relation) -> Relation:
    closure = set(relation)
    closure.update((b, a) for a, b in relation)
    return closure


def transitive_closure(elements: Sequence[object], relation: Relation) -> Relation:
    closure = set(relation)

    changed = True
    while changed:
        changed = False
        new_pairs: Relation = set()
        for a, b in closure:
            for c, d in closure:
                if b == c and (a, d) not in closure:
                    new_pairs.add((a, d))
        if new_pairs:
            closure.update(new_pairs)
            changed = True

    # Keeps output order predictable for later formatting by relying on the element list.
    valid_pairs = {(a, b) for a in elements for b in elements}
    return closure & valid_pairs


def ordered_relation(elements: Sequence[object], relation: Relation) -> List[Tuple[object, object]]:
    index = {value: position for position, value in enumerate(elements)}
    return sorted(relation, key=lambda pair: (index[pair[0]], index[pair[1]]))


def format_relation(elements: Sequence[object], relation: Relation) -> str:
    pairs = ordered_relation(elements, relation)
    return "{" + ", ".join(f"({a}, {b})" for a, b in pairs) + "}"


def analyze_relation(elements_raw: str, relation_raw: str) -> dict:
    elements = parse_set_input(elements_raw.strip())
    relation = parse_relation_input(relation_raw.strip(), elements)

    results = {
        "elements": elements,
        "relation": relation,
        "reflexive": is_reflexive(elements, relation),
        "symmetric": is_symmetric(relation),
        "transitive": is_transitive(relation),
    }
    results["reflexive_closure"] = reflexive_closure(elements, relation)
    results["symmetric_closure"] = symmetric_closure(relation)
    results["transitive_closure"] = transitive_closure(elements, relation)
    return results


def format_analysis(results: dict) -> str:
    elements = results["elements"]
    lines = [
        "Property Analysis",
        f"Reflexive: {results['reflexive']}",
        f"Symmetric: {results['symmetric']}",
        f"Transitive: {results['transitive']}",
        "",
        "Closure Results",
        f"Original Relation: {format_relation(elements, results['relation'])}",
        f"Reflexive Closure: {format_relation(elements, results['reflexive_closure'])}",
        f"Symmetric Closure: {format_relation(elements, results['symmetric_closure'])}",
        f"Transitive Closure: {format_relation(elements, results['transitive_closure'])}",
    ]
    return "\n".join(lines)


def build_graph(elements: Sequence[object], relation: Relation) -> nx.DiGraph:
    import networkx as nx

    graph = nx.DiGraph()
    graph.add_nodes_from(elements)
    graph.add_edges_from(ordered_relation(elements, relation))
    return graph


def draw_graphs(elements: Sequence[object], graphs: Iterable[Tuple[str, Relation]]) -> None:
    import matplotlib.pyplot as plt
    import networkx as nx

    graph_items = list(graphs)
    count = len(graph_items)
    cols = 2
    rows = (count + cols - 1) // cols

    figure, axes = plt.subplots(rows, cols, figsize=(7 * cols, 5 * rows))
    if not isinstance(axes, (list, tuple)):
        try:
            axes = axes.flatten()
        except AttributeError:
            axes = [axes]
    else:
        flattened = []
        for axis in axes:
            if isinstance(axis, (list, tuple)):
                flattened.extend(axis)
            else:
                flattened.append(axis)
        axes = flattened

    layout_graph = nx.DiGraph()
    layout_graph.add_nodes_from(elements)
    layout_graph.add_edges_from(
        edge for _, relation in graph_items for edge in ordered_relation(elements, relation)
    )
    positions = nx.spring_layout(layout_graph, seed=42)

    for axis, (title, relation) in zip(axes, graph_items):
        graph = build_graph(elements, relation)
        nx.draw_networkx_nodes(graph, positions, ax=axis, node_color="#B7E4C7", node_size=1400)
        nx.draw_networkx_labels(graph, positions, ax=axis, font_size=11, font_weight="bold")
        nx.draw_networkx_edges(
            graph,
            positions,
            ax=axis,
            edge_color="#1D3557",
            arrows=True,
            arrowsize=20,
            connectionstyle="arc3,rad=0.12",
            min_source_margin=18,
            min_target_margin=18,
        )
        axis.set_title(title)
        axis.axis("off")

    for axis in axes[count:]:
        axis.axis("off")

    figure.suptitle("Relation Analysis and Closure Visualization", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.show()


class RelationAnalyzerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Relation Analyzer")
        self.root.geometry("860x700")
        self.root.configure(bg="#F4F1EA")

        self.latest_results: dict | None = None

        self.build_ui()

    def build_ui(self) -> None:
        title = tk.Label(
            self.root,
            text="Relation Analyzer with Closure Operations",
            font=("Segoe UI", 18, "bold"),
            bg="#F4F1EA",
            fg="#1F3A5F",
        )
        title.pack(pady=(18, 6))

        subtitle = tk.Label(
            self.root,
            text="Analyze reflexive, symmetric, and transitive properties, then visualize closures.",
            font=("Segoe UI", 10),
            bg="#F4F1EA",
            fg="#4A5568",
        )
        subtitle.pack(pady=(0, 16))

        form = tk.Frame(self.root, bg="#FFFFFF", bd=1, relief="solid", padx=18, pady=18)
        form.pack(fill="x", padx=20)

        tk.Label(
            form,
            text="Finite Set A",
            font=("Segoe UI", 11, "bold"),
            bg="#FFFFFF",
            fg="#1F2937",
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            form,
            text="Example: {1, 2, 3}",
            font=("Segoe UI", 9),
            bg="#FFFFFF",
            fg="#6B7280",
        ).grid(row=1, column=0, sticky="w", pady=(0, 6))

        self.set_entry = tk.Entry(form, font=("Consolas", 11), width=60, bd=1, relief="solid")
        self.set_entry.grid(row=2, column=0, sticky="ew", pady=(0, 14))

        tk.Label(
            form,
            text="Relation R on A",
            font=("Segoe UI", 11, "bold"),
            bg="#FFFFFF",
            fg="#1F2937",
        ).grid(row=3, column=0, sticky="w")
        tk.Label(
            form,
            text="Example: {(1, 2), (2, 3)}",
            font=("Segoe UI", 9),
            bg="#FFFFFF",
            fg="#6B7280",
        ).grid(row=4, column=0, sticky="w", pady=(0, 6))

        self.relation_entry = tk.Entry(form, font=("Consolas", 11), width=60, bd=1, relief="solid")
        self.relation_entry.grid(row=5, column=0, sticky="ew")
        form.grid_columnconfigure(0, weight=1)

        button_row = tk.Frame(self.root, bg="#F4F1EA")
        button_row.pack(fill="x", padx=20, pady=16)

        tk.Button(
            button_row,
            text="Analyze Relation",
            font=("Segoe UI", 10, "bold"),
            bg="#2D6A4F",
            fg="white",
            activebackground="#1F513D",
            activeforeground="white",
            padx=16,
            pady=8,
            command=self.run_analysis,
        ).pack(side="left")

        tk.Button(
            button_row,
            text="Show Graphs",
            font=("Segoe UI", 10, "bold"),
            bg="#1D4E89",
            fg="white",
            activebackground="#173D6B",
            activeforeground="white",
            padx=16,
            pady=8,
            command=self.show_graphs,
        ).pack(side="left", padx=10)

        tk.Button(
            button_row,
            text="Load Sample",
            font=("Segoe UI", 10),
            bg="#E9C46A",
            fg="#1F2937",
            activebackground="#D4AF50",
            padx=14,
            pady=8,
            command=self.load_sample,
        ).pack(side="left")

        tk.Button(
            button_row,
            text="Clear",
            font=("Segoe UI", 10),
            bg="#DAD7CD",
            fg="#1F2937",
            activebackground="#C7C3B8",
            padx=14,
            pady=8,
            command=self.clear_all,
        ).pack(side="left", padx=10)

        output_card = tk.Frame(self.root, bg="#FFFFFF", bd=1, relief="solid")
        output_card.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        tk.Label(
            output_card,
            text="Analysis Output",
            font=("Segoe UI", 12, "bold"),
            bg="#FFFFFF",
            fg="#1F2937",
            anchor="w",
            padx=16,
            pady=12,
        ).pack(fill="x")

        self.output = scrolledtext.ScrolledText(
            output_card,
            font=("Consolas", 11),
            wrap="word",
            bd=0,
            padx=16,
            pady=8,
            height=20,
        )
        self.output.pack(fill="both", expand=True)
        self.output.insert(
            "1.0",
            "Enter a finite set and a relation, then click 'Analyze Relation'.\n\n"
            "Use 'Show Graphs' after analysis to open the directed graph windows.",
        )
        self.output.configure(state="disabled")

    def set_output(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", tk.END)
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def load_sample(self) -> None:
        self.set_entry.delete(0, tk.END)
        self.set_entry.insert(0, "{1, 2, 3}")
        self.relation_entry.delete(0, tk.END)
        self.relation_entry.insert(0, "{(1, 2), (2, 3)}")
        self.set_output("Sample input loaded.\n\nClick 'Analyze Relation' to see the results.")

    def clear_all(self) -> None:
        self.set_entry.delete(0, tk.END)
        self.relation_entry.delete(0, tk.END)
        self.latest_results = None
        self.set_output(
            "Enter a finite set and a relation, then click 'Analyze Relation'.\n\n"
            "Use 'Show Graphs' after analysis to open the directed graph windows."
        )

    def run_analysis(self) -> None:
        try:
            self.latest_results = analyze_relation(self.set_entry.get(), self.relation_entry.get())
        except ValueError as error:
            messagebox.showerror("Input Error", str(error))
            return

        self.set_output(format_analysis(self.latest_results))

    def show_graphs(self) -> None:
        if self.latest_results is None:
            messagebox.showinfo("Analyze First", "Run the relation analysis before opening graphs.")
            return

        try:
            draw_graphs(
                self.latest_results["elements"],
                [
                    ("Original Relation", self.latest_results["relation"]),
                    ("Reflexive Closure", self.latest_results["reflexive_closure"]),
                    ("Symmetric Closure", self.latest_results["symmetric_closure"]),
                    ("Transitive Closure", self.latest_results["transitive_closure"]),
                ],
            )
        except ImportError as exc:
            missing_library = str(exc).split("'")[1] if "'" in str(exc) else "a required library"
            messagebox.showwarning(
                "Missing Dependency",
                f"Visualization requires {missing_library}.\n\n"
                "Install it with:\npip install matplotlib networkx",
            )


def main() -> None:
    root = tk.Tk()
    RelationAnalyzerApp(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        print(f"\nInput error: {error}")

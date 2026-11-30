from pathlib import Path

from workflow.compiled_graph import (
    get_compiled_graph
)


# ==========================================
# GRAPH VISUALIZER
# ==========================================

class GraphVisualizer:

    def __init__(self):

        self.output_directory = (
            Path(__file__).resolve().parents[1]
            / "docs"
        )

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

    # ==========================================
    # 1. GET GRAPH
    # ==========================================

    def get_graph(self):

        compiled_graph = get_compiled_graph()

        return compiled_graph.get_graph()

    # ==========================================
    # 2. GENERATE MERMAID DIAGRAM
    # ==========================================

    def generate_mermaid(self) -> str:

        graph = self.get_graph()

        return graph.draw_mermaid()

    # ==========================================
    # 3. SAVE MERMAID FILE
    # ==========================================

    def save_mermaid(self) -> Path:

        mermaid_code = self.generate_mermaid()

        output_path = (
            self.output_directory
            / "workflow_architecture.mmd"
        )

        output_path.write_text(
            mermaid_code,
            encoding="utf-8"
        )

        return output_path

    # ==========================================
    # 4. SAVE PNG IMAGE
    # ==========================================

    def save_png(self) -> Path:

        graph = self.get_graph()

        output_path = (
            self.output_directory
            / "workflow_architecture.png"
        )

        image_bytes = graph.draw_mermaid_png()

        output_path.write_bytes(image_bytes)

        return output_path

    # ==========================================
    # 5. PRINT GRAPH INFORMATION
    # ==========================================

    def print_graph_information(self):

        graph = self.get_graph()

        print("\n========== GRAPH NODES ==========")

        for index, node in enumerate(
            graph.nodes.keys(),
            start=1
        ):

            print(f"{index}. {node}")

        print("\n========== GRAPH EDGES ==========")

        for edge in graph.edges:

            edge_type = (
                "Conditional"
                if edge.conditional
                else "Direct"
            )

            print(
                f"{edge.source} -> "
                f"{edge.target} "
                f"[{edge_type}]"
            )

        print("\n========== GRAPH SUMMARY ==========")

        print("Total nodes:", len(graph.nodes))

        print("Total edges:", len(graph.edges))

        print(
            "Conditional edges:",
            sum(
                edge.conditional
                for edge in graph.edges
            )
        )


# Shared visualizer

graph_visualizer = GraphVisualizer()


# ==========================================
# MAIN
# ==========================================

def main():

    print("\nGenerating workflow architecture...")

    graph_visualizer.print_graph_information()

    mermaid_path = graph_visualizer.save_mermaid()

    print("\nMermaid file generated successfully.")

    print("Location:", mermaid_path)

    try:

        png_path = graph_visualizer.save_png()

        print("\nPNG image generated successfully.")

        print("Location:", png_path)

    except Exception as error:

        print("\nPNG generation failed.")

        print("Reason:", str(error))

        print(
            "The Mermaid file is still available."
        )


if __name__ == "__main__":

    main()
from collections import deque

from database.schema_extractor import extract_schema


class SchemaRegistry:

    def __init__(self):

        self._schema = None

    # ==========================================
    # LOAD AND CACHE SCHEMA
    # ==========================================

    def load_schema(self):

        if self._schema is None:

            self._schema = extract_schema()

        return self._schema

    # ==========================================
    # REFRESH SCHEMA
    # ==========================================

    def refresh_schema(self):

        self._schema = extract_schema()

        return self._schema

    # ==========================================
    # GET ALL TABLES
    # ==========================================

    def get_tables(self):

        schema = self.load_schema()

        return list(schema.keys())

    # ==========================================
    # VALIDATE TABLE
    # ==========================================

    def table_exists(self, table_name):

        schema = self.load_schema()

        return table_name in schema

    # ==========================================
    # GET TABLE METADATA
    # ==========================================

    def get_table(self, table_name):

        schema = self.load_schema()

        if table_name not in schema:

            raise ValueError(
                f"Unknown table: {table_name}"
            )

        return schema[table_name]

    # ==========================================
    # GET COLUMNS
    # ==========================================

    def get_columns(self, table_name):

        metadata = self.get_table(table_name)

        return [
            column["name"]
            for column in metadata["columns"]
        ]

    # ==========================================
    # VALIDATE COLUMN
    # ==========================================

    def column_exists(self, table_name, column_name):

        if not self.table_exists(table_name):
            return False

        return column_name in self.get_columns(
            table_name
        )

    # ==========================================
    # GET RELEVANT SCHEMA
    # ==========================================

    def get_relevant_schema(self, table_names):

        return {
            table_name: self.get_table(table_name)
            for table_name in table_names
        }

    # ==========================================
    # BUILD RELATIONSHIP GRAPH
    # ==========================================

    def build_relationship_graph(self):

        schema = self.load_schema()

        graph = {
            table_name: set()
            for table_name in schema
        }

        for table_name, metadata in schema.items():

            for fk in metadata["foreign_keys"]:

                referenced_table = fk["referenced_table"]

                if referenced_table in graph:

                    graph[table_name].add(
                        referenced_table
                    )

                    graph[referenced_table].add(
                        table_name
                    )

        return graph

    # ==========================================
    # FIND JOIN PATH
    # ==========================================

    def find_join_path(self, source, target):

        if not self.table_exists(source):
            raise ValueError(f"Unknown table: {source}")

        if not self.table_exists(target):
            raise ValueError(f"Unknown table: {target}")

        graph = self.build_relationship_graph()

        queue = deque([[source]])

        visited = {source}

        while queue:

            path = queue.popleft()

            current = path[-1]

            if current == target:

                return path

            for neighbor in sorted(graph[current]):

                if neighbor not in visited:

                    visited.add(neighbor)

                    queue.append(
                        path + [neighbor]
                    )

        return None

    # ==========================================
    # INCLUDE INTERMEDIATE JOIN TABLES
    # ==========================================

    def expand_related_tables(self, table_names):

        if not table_names:
            return []

        for table_name in table_names:

            if not self.table_exists(table_name):

                raise ValueError(
                    f"Unknown table: {table_name}"
                )

        expanded_tables = set(table_names)

        source = table_names[0]

        for target in table_names[1:]:

            path = self.find_join_path(
                source,
                target
            )

            if path is None:

                raise ValueError(
                    f"No JOIN path between "
                    f"{source} and {target}"
                )

            expanded_tables.update(path)

        return sorted(expanded_tables)

    # ==========================================
    # GENERATE LLM SCHEMA CONTEXT
    # ==========================================

    def generate_schema_context(self, table_names):

        expanded_tables = self.expand_related_tables(
            table_names
        )

        schema = self.get_relevant_schema(
            expanded_tables
        )

        context = []

        for table_name, metadata in schema.items():

            context.append(
                f"TABLE: {table_name}"
            )

            context.append("COLUMNS:")

            for column in metadata["columns"]:

                description = (
                    f"  - {column['name']}: "
                    f"{column['data_type']}"
                )

                if not column["nullable"]:

                    description += " NOT NULL"

                if column["enum_values"]:

                    description += (
                        f" | Allowed values: "
                        f"{column['enum_values']}"
                    )

                context.append(description)

            primary_keys = metadata["primary_keys"]

            if primary_keys:

                context.append(
                    "PRIMARY KEY: "
                    + ", ".join(primary_keys)
                )

            for constraint in metadata["unique_constraints"]:

                context.append(
                    "UNIQUE: "
                    + ", ".join(constraint["columns"])
                )

            for fk in metadata["foreign_keys"]:

                referenced_table = fk["referenced_table"]

                if referenced_table not in schema:
                    continue

                source_columns = ", ".join(
                    fk["columns"]
                )

                target_columns = ", ".join(
                    fk["referenced_columns"]
                )

                context.append(
                    f"FOREIGN KEY: "
                    f"{table_name}({source_columns}) "
                    f"-> "
                    f"{referenced_table}({target_columns})"
                )

            context.append("")

        return "\n".join(context)


# Shared registry instance
schema_registry = SchemaRegistry()
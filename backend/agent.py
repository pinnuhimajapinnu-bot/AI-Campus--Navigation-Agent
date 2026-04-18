import heapq
from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal, URIRef
from rdflib.namespace import XSD
import os

CAMPUS = Namespace("http://vitap.ac.in/campus#")

class NavigationAgent:
    """
    Intelligent Navigation Agent for VIT-AP Campus.

    Combines:
      - Dijkstra's algorithm for shortest path computation
      - RDF Knowledge Graph for semantic campus information
      - SPARQL queries for reasoning over location metadata
    """

    def __init__(self, graph: dict, rdf_path: str = None):
        self.graph = graph
        self.rdf_graph = Graph()

        # Load RDF knowledge base if available
        if rdf_path and os.path.exists(rdf_path):
            self.rdf_graph.parse(rdf_path, format="xml")
            print(f"[NavigationAgent] RDF knowledge base loaded: {len(self.rdf_graph)} triples")
        else:
            print("[NavigationAgent] No RDF file found, running without semantic layer.")

    # ─── CORE PATHFINDING ────────────────────────────────────────────────────

    def shortest_path(self, start: str, goal: str):
        """
        Compute shortest path using Dijkstra's algorithm.
        Returns (cost, path_list) or (inf, []) if unreachable.
        """
        if start not in self.graph:
            return float("inf"), []
        if goal not in self.graph:
            return float("inf"), []

        queue = [(0, start, [])]
        visited = set()

        while queue:
            cost, node, path = heapq.heappop(queue)

            if node in visited:
                continue

            path = path + [node]
            visited.add(node)

            if node == goal:
                return cost, path

            for neighbor, weight in self.graph[node].items():
                if neighbor not in visited:
                    heapq.heappush(queue, (cost + weight, neighbor, path))

        return float("inf"), []

    def all_shortest_paths(self, start: str):
        """
        Compute shortest paths from start to ALL other nodes (Dijkstra full run).
        Returns dict: {node: (cost, path)}
        """
        dist = {n: float("inf") for n in self.graph}
        prev = {n: None for n in self.graph}
        dist[start] = 0
        queue = [(0, start)]

        while queue:
            cost, node = heapq.heappop(queue)
            if cost > dist[node]:
                continue
            for neighbor, weight in self.graph[node].items():
                alt = dist[node] + weight
                if alt < dist[neighbor]:
                    dist[neighbor] = alt
                    prev[neighbor] = node
                    heapq.heappush(queue, (alt, neighbor))

        # Reconstruct all paths
        results = {}
        for node in self.graph:
            if node == start:
                continue
            path = []
            cur = node
            while cur:
                path.insert(0, cur)
                cur = prev[cur]
            results[node] = (dist[node], path)

        return results

    # ─── RDF / SEMANTIC LAYER ────────────────────────────────────────────────

    def get_location_info(self, location_id: str) -> dict:
        """
        Query RDF knowledge graph for metadata about a location.
        Uses SPARQL to retrieve fullName, description, openingHours, type.
        """
        info = {
            "id": location_id,
            "fullName": location_id,
            "description": "Campus location",
            "openingHours": "N/A",
            "type": "Location"
        }

        if len(self.rdf_graph) == 0:
            return info

        sparql_query = f"""
        PREFIX campus: <http://vitap.ac.in/campus#>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

        SELECT ?fullName ?description ?openingHours ?type WHERE {{
            campus:{location_id} campus:fullName ?fullName .
            OPTIONAL {{ campus:{location_id} campus:description ?description . }}
            OPTIONAL {{ campus:{location_id} campus:openingHours ?openingHours . }}
            OPTIONAL {{ campus:{location_id} rdf:type ?type . }}
        }}
        LIMIT 1
        """

        try:
            results = self.rdf_graph.query(sparql_query)
            for row in results:
                info["fullName"]     = str(row.fullName) if row.fullName else location_id
                info["description"]  = str(row.description) if row.description else "Campus location"
                info["openingHours"] = str(row.openingHours) if row.openingHours else "N/A"
                if row.type:
                    type_str = str(row.type).split("#")[-1]
                    info["type"] = type_str
        except Exception as e:
            print(f"[NavigationAgent] SPARQL query error: {e}")

        return info

    def get_all_locations(self) -> list:
        """
        Query RDF to get full metadata for all campus locations.
        """
        locations = []

        if len(self.rdf_graph) == 0:
            for node in self.graph:
                locations.append({"id": node, "fullName": node, "type": "Location"})
            return locations

        sparql_query = """
        PREFIX campus: <http://vitap.ac.in/campus#>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>

        SELECT ?loc ?fullName ?description ?openingHours ?type WHERE {
            ?loc campus:fullName ?fullName .
            OPTIONAL { ?loc campus:description ?description . }
            OPTIONAL { ?loc campus:openingHours ?openingHours . }
            OPTIONAL { ?loc rdf:type ?type .
                       FILTER(?type != owl:NamedIndividual) }
        }
        """

        try:
            results = self.rdf_graph.query(sparql_query)
            for row in results:
                loc_id = str(row.loc).split("#")[-1]
                if loc_id in self.graph:
                    type_str = str(row.type).split("#")[-1] if row.type else "Location"
                    locations.append({
                        "id":           loc_id,
                        "fullName":     str(row.fullName),
                        "description":  str(row.description) if row.description else "",
                        "openingHours": str(row.openingHours) if row.openingHours else "N/A",
                        "type":         type_str
                    })
        except Exception as e:
            print(f"[NavigationAgent] SPARQL error in get_all_locations: {e}")
            for node in self.graph:
                locations.append({"id": node, "fullName": node, "type": "Location"})

        return locations

    def get_neighbors(self, location_id: str) -> list:
        """
        Get all directly connected neighbors with edge weights from JSON graph,
        enriched with RDF metadata.
        """
        neighbors = []
        for neighbor, weight in self.graph.get(location_id, {}).items():
            info = self.get_location_info(neighbor)
            neighbors.append({
                "id":       neighbor,
                "fullName": info.get("fullName", neighbor),
                "weight":   weight
            })
        return sorted(neighbors, key=lambda x: x["weight"])

    # ─── REASONING ────────────────────────────────────────────────────────────

    def recommend_route(self, start: str, goal: str, preference: str = "shortest") -> dict:
        """
        Intelligent route recommendation with reasoning.
        preference: 'shortest' | 'fewest_hops'
        """
        if preference == "fewest_hops":
            # BFS for fewest hops
            from collections import deque
            queue = deque([(start, [start])])
            visited = set()
            while queue:
                node, path = queue.popleft()
                if node in visited:
                    continue
                visited.add(node)
                if node == goal:
                    cost = sum(self.graph[path[i]][path[i+1]] for i in range(len(path)-1))
                    return {"path": path, "cost": cost, "hops": len(path)-1, "strategy": "fewest_hops"}
                for neighbor in self.graph.get(node, {}):
                    if neighbor not in visited:
                        queue.append((neighbor, path + [neighbor]))
            return {"path": [], "cost": float("inf"), "hops": 0, "strategy": "fewest_hops"}

        # Default: Dijkstra shortest
        cost, path = self.shortest_path(start, goal)
        return {
            "path":     path,
            "cost":     cost,
            "hops":     len(path) - 1,
            "strategy": "shortest"
        }

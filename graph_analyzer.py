"""
Graph Analyzer Module
Analyzes the graph of nodes and connections to find direct input-to-output mappings.
"""

from typing import Dict, List, Set, Tuple
from collections import defaultdict, deque


class GraphAnalyzer:
    """Analyzes graph structure to find input-to-output paths."""
    
    def __init__(self, nodes: Dict[str, Dict], connections: List[Dict]):
        """
        Initialize the graph analyzer.
        
        Args:
            nodes: Dictionary mapping node IDs to node information
            connections: List of connection dictionaries with 'from' and 'to' keys
        """
        self.nodes = nodes
        self.connections = connections
        
        # Build adjacency list for efficient graph traversal
        self.graph = self._build_graph()
        
        # Identify input and output nodes
        self.input_nodes = self._get_nodes_by_type('input')
        self.output_nodes = self._get_nodes_by_type('output')
    
    def _build_graph(self) -> Dict[str, List[str]]:
        """
        Build an adjacency list representation of the graph.
        
        Returns:
            Dictionary mapping each node to its list of connected nodes
        """
        graph = defaultdict(list)
        
        for connection in self.connections:
            from_node = connection['from']
            to_node = connection['to']
            graph[from_node].append(to_node)
        
        return graph
    
    def _get_nodes_by_type(self, node_type: str) -> List[str]:
        """
        Get all nodes of a specific type.
        
        Args:
            node_type: Type of node ('input', 'output', or 'intermediate')
            
        Returns:
            List of node IDs
        """
        return [
            node_id 
            for node_id, node_info in self.nodes.items() 
            if node_info['type'] == node_type
        ]
    
    def find_input_output_mappings(self) -> List[Tuple[str, str]]:
        """
        Find all direct mappings from input nodes to output nodes.
        
        This method traces all paths from inputs to outputs through the graph,
        ignoring the intermediate logic blocks.
        
        Returns:
            List of tuples (output_node, input_node) representing the mappings
        """
        mappings = []
        
        # For each output node, find all input nodes that can reach it
        for output_node in self.output_nodes:
            reachable_inputs = self._find_reachable_inputs(output_node)
            
            for input_node in reachable_inputs:
                mappings.append((output_node, input_node))
        
        # Sort mappings for consistent output
        mappings.sort(key=lambda x: (x[0], x[1]))
        
        return mappings
    
    def _find_reachable_inputs(self, target_node: str) -> Set[str]:
        """
        Find all input nodes that can reach the target node through any path.
        
        This uses a reverse breadth-first search (BFS) from the target node
        to find all input nodes that connect to it.
        
        Args:
            target_node: The node to search backwards from (typically an output)
            
        Returns:
            Set of input node IDs that can reach the target
        """
        # Build reverse graph (to traverse backwards)
        reverse_graph = defaultdict(list)
        for connection in self.connections:
            from_node = connection['from']
            to_node = connection['to']
            reverse_graph[to_node].append(from_node)
        
        # BFS from target node backwards
        visited = set()
        queue = deque([target_node])
        reachable_inputs = set()
        
        while queue:
            current = queue.popleft()
            
            if current in visited:
                continue
            
            visited.add(current)
            
            # Check if this is an input node
            if current in self.input_nodes:
                reachable_inputs.add(current)
            
            # Add predecessors to queue
            for predecessor in reverse_graph.get(current, []):
                if predecessor not in visited:
                    queue.append(predecessor)
        
        return reachable_inputs
    
    def get_path_from_input_to_output(self, input_node: str, output_node: str) -> List[str]:
        """
        Find a path from an input node to an output node (for debugging).
        
        Args:
            input_node: Starting input node
            output_node: Target output node
            
        Returns:
            List of node IDs representing the path, or empty list if no path exists
        """
        if input_node not in self.nodes or output_node not in self.nodes:
            return []
        
        # BFS to find path
        visited = set()
        queue = deque([(input_node, [input_node])])
        
        while queue:
            current, path = queue.popleft()
            
            if current == output_node:
                return path
            
            if current in visited:
                continue
            
            visited.add(current)
            
            for neighbor in self.graph.get(current, []):
                if neighbor not in visited:
                    queue.append((neighbor, path + [neighbor]))
        
        return []
    
    def get_statistics(self) -> Dict[str, int]:
        """
        Get statistics about the graph.
        
        Returns:
            Dictionary with various statistics
        """
        return {
            'total_nodes': len(self.nodes),
            'input_nodes': len(self.input_nodes),
            'output_nodes': len(self.output_nodes),
            'intermediate_nodes': len(self.nodes) - len(self.input_nodes) - len(self.output_nodes),
            'total_connections': len(self.connections)
        }
    
    def validate_graph(self) -> Dict[str, any]:
        """
        Validate the graph structure and return potential issues.
        
        Returns:
            Dictionary with validation results
        """
        issues = []
        warnings = []
        
        # Check if we have inputs and outputs
        if not self.input_nodes:
            issues.append("No input nodes detected")
        
        if not self.output_nodes:
            issues.append("No output nodes detected")
        
        # Check for disconnected outputs
        for output_node in self.output_nodes:
            reachable = self._find_reachable_inputs(output_node)
            if not reachable:
                warnings.append(f"Output '{output_node}' has no connected inputs")
        
        # Check for orphaned inputs
        for input_node in self.input_nodes:
            has_output = False
            for output_node in self.output_nodes:
                reachable = self._find_reachable_inputs(output_node)
                if input_node in reachable:
                    has_output = True
                    break
            
            if not has_output:
                warnings.append(f"Input '{input_node}' doesn't connect to any output")
        
        return {
            'is_valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings
        }

"""
Network Visualizer Module
Creates interactive network graphs showing connections between nodes.
"""

import plotly.graph_objects as go
import networkx as nx
from typing import Dict, List, Tuple


class NetworkVisualizer:
    """Creates interactive network visualizations of node connections."""
    
    def __init__(self, nodes: Dict[str, Dict], connections: List[Dict]):
        """
        Initialize the visualizer.
        
        Args:
            nodes: Dictionary mapping node IDs to node information
            connections: List of connection dictionaries
        """
        self.nodes = nodes
        self.connections = connections
        
    def create_flow_diagram(self, highlight_mappings: List[Tuple[str, str]] = None) -> go.Figure:
        """
        Create an interactive flow diagram showing all nodes and connections.
        
        Args:
            highlight_mappings: List of (output, input) tuples to highlight
            
        Returns:
            Plotly figure object
        """
        # Create a directed graph
        G = nx.DiGraph()
        
        # Add nodes with their types
        for node_id, node_info in self.nodes.items():
            G.add_node(node_id, 
                      node_type=node_info['type'],
                      label=node_info['label'])
        
        # Add edges
        for conn in self.connections:
            if conn['from'] in G.nodes and conn['to'] in G.nodes:
                G.add_edge(conn['from'], conn['to'])
        
        # Use hierarchical layout for better visualization
        pos = self._hierarchical_layout(G)
        
        # Create edge traces
        edge_trace = self._create_edge_trace(G, pos)
        
        # Create node traces (separate for each type)
        node_traces = self._create_node_traces(G, pos)
        
        # Create the figure
        fig = go.Figure(data=[edge_trace] + node_traces)
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Logic Flow Network Diagram",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20}
            },
            showlegend=True,
            hovermode='closest',
            margin=dict(b=20, l=5, r=5, t=60),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='rgba(250,250,250,0.95)',
            height=600,
        )
        
        return fig
    
    def create_input_output_map(self, mappings: List[Tuple[str, str]]) -> go.Figure:
        """
        Create a simplified mind map showing only input-to-output mappings.
        
        Args:
            mappings: List of (output, input) tuples
            
        Returns:
            Plotly figure object
        """
        # Create a bipartite graph
        G = nx.Graph()
        
        # Collect unique inputs and outputs
        inputs = set()
        outputs = set()
        
        for output, input_node in mappings:
            inputs.add(input_node)
            outputs.add(output)
            G.add_edge(input_node, output)
        
        # Create bipartite layout
        pos = self._bipartite_layout(list(inputs), list(outputs))
        
        # Create edge traces with colors
        edge_traces = self._create_colored_edge_traces(G, pos, mappings)
        
        # Create node traces
        input_trace = self._create_bipartite_node_trace(
            list(inputs), pos, 'Input Nodes', '#3498db', 'circle'
        )
        output_trace = self._create_bipartite_node_trace(
            list(outputs), pos, 'Output Nodes', '#e74c3c', 'diamond'
        )
        
        # Create the figure
        fig = go.Figure(data=edge_traces + [input_trace, output_trace])
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Input → Output Mapping Mind Map",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20}
            },
            showlegend=True,
            hovermode='closest',
            margin=dict(b=20, l=5, r=5, t=60),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='rgba(250,250,250,0.95)',
            height=600,
        )
        
        return fig
    
    def _hierarchical_layout(self, G: nx.DiGraph) -> Dict:
        """
        Create a hierarchical layout based on node types.
        Inputs on left, outputs on right, intermediates in middle.
        
        Args:
            G: NetworkX graph
            
        Returns:
            Dictionary of node positions
        """
        pos = {}
        
        # Separate nodes by type
        inputs = [n for n in G.nodes() if self.nodes[n]['type'] == 'input']
        outputs = [n for n in G.nodes() if self.nodes[n]['type'] == 'output']
        intermediates = [n for n in G.nodes() if self.nodes[n]['type'] == 'intermediate']
        
        # Position inputs on the left
        for i, node in enumerate(inputs):
            pos[node] = (0, i * 1.5)
        
        # Position outputs on the right
        for i, node in enumerate(outputs):
            pos[node] = (4, i * 1.5)
        
        # Position intermediates in the middle using spring layout
        if intermediates:
            subG = G.subgraph(intermediates)
            if len(subG.nodes()) > 0:
                try:
                    sub_pos = nx.spring_layout(subG, k=1, iterations=50)
                    for node, (x, y) in sub_pos.items():
                        pos[node] = (2 + x, y * 3)
                except:
                    # Fallback to simple vertical layout
                    for i, node in enumerate(intermediates):
                        pos[node] = (2, i * 1.5)
        
        return pos
    
    def _bipartite_layout(self, inputs: List[str], outputs: List[str]) -> Dict:
        """
        Create a bipartite layout with inputs on left and outputs on right.
        
        Args:
            inputs: List of input node IDs
            outputs: List of output node IDs
            
        Returns:
            Dictionary of node positions
        """
        pos = {}
        
        # Position inputs on the left
        input_spacing = 1.0
        for i, node in enumerate(inputs):
            pos[node] = (0, i * input_spacing)
        
        # Position outputs on the right
        output_spacing = 1.0
        for i, node in enumerate(outputs):
            pos[node] = (3, i * output_spacing)
        
        return pos
    
    def _create_edge_trace(self, G: nx.DiGraph, pos: Dict) -> go.Scatter:
        """Create edge trace for the graph."""
        edge_x = []
        edge_y = []
        
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=1.5, color='#95a5a6'),
            hoverinfo='none',
            mode='lines',
            name='Connections',
            showlegend=False
        )
        
        return edge_trace
    
    def _create_node_traces(self, G: nx.DiGraph, pos: Dict) -> List[go.Scatter]:
        """Create node traces separated by type."""
        traces = []
        
        # Color and symbol mapping
        type_config = {
            'input': {'color': '#3498db', 'symbol': 'circle', 'name': 'Input Nodes'},
            'output': {'color': '#e74c3c', 'symbol': 'diamond', 'name': 'Output Nodes'},
            'intermediate': {'color': '#95a5a6', 'symbol': 'square', 'name': 'Logic Blocks'}
        }
        
        for node_type, config in type_config.items():
            node_x = []
            node_y = []
            node_text = []
            
            for node in G.nodes():
                if self.nodes[node]['type'] == node_type:
                    x, y = pos[node]
                    node_x.append(x)
                    node_y.append(y)
                    node_text.append(self.nodes[node]['label'])
            
            if node_x:  # Only create trace if nodes of this type exist
                node_trace = go.Scatter(
                    x=node_x, y=node_y,
                    mode='markers+text',
                    text=node_text,
                    textposition="top center",
                    textfont=dict(size=10),
                    hoverinfo='text',
                    marker=dict(
                        symbol=config['symbol'],
                        size=20,
                        color=config['color'],
                        line=dict(width=2, color='white')
                    ),
                    name=config['name']
                )
                traces.append(node_trace)
        
        return traces
    
    def _create_colored_edge_traces(self, G: nx.Graph, pos: Dict, 
                                    mappings: List[Tuple[str, str]]) -> List[go.Scatter]:
        """Create colored edge traces for input-output mappings."""
        # Color palette for different connections
        colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6', 
                 '#1abc9c', '#e67e22', '#34495e', '#16a085', '#c0392b']
        
        edge_traces = []
        
        for idx, (output, input_node) in enumerate(mappings):
            if input_node in pos and output in pos:
                x0, y0 = pos[input_node]
                x1, y1 = pos[output]
                
                color = colors[idx % len(colors)]
                
                edge_trace = go.Scatter(
                    x=[x0, x1, None],
                    y=[y0, y1, None],
                    line=dict(width=2, color=color),
                    hoverinfo='text',
                    hovertext=f"{input_node} → {output}",
                    mode='lines',
                    showlegend=False,
                    opacity=0.7
                )
                edge_traces.append(edge_trace)
        
        return edge_traces
    
    def _create_bipartite_node_trace(self, nodes: List[str], pos: Dict, 
                                     name: str, color: str, symbol: str) -> go.Scatter:
        """Create node trace for bipartite graph."""
        node_x = []
        node_y = []
        node_text = []
        
        for node in nodes:
            if node in pos:
                x, y = pos[node]
                node_x.append(x)
                node_y.append(y)
                node_text.append(node)
        
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text',
            text=node_text,
            textposition="middle right" if "Input" in name else "middle left",
            textfont=dict(size=11, color='#2c3e50'),
            hoverinfo='text',
            marker=dict(
                symbol=symbol,
                size=25,
                color=color,
                line=dict(width=2, color='white')
            ),
            name=name
        )
        
        return node_trace

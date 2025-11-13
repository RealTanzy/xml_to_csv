"""
SVG Parser Module
Extracts nodes and connections from SVG logic flow diagrams.
"""

import xml.etree.ElementTree as ET
import re
from typing import Dict, List, Tuple, Set


class SVGParser:
    """Parser for SVG logic flow diagrams."""
    
    def __init__(self):
        """Initialize the SVG parser."""
        # SVG namespace
        self.ns = {'svg': 'http://www.w3.org/2000/svg'}
        
    def parse_svg(self, svg_content: str) -> Tuple[Dict[str, Dict], List[Dict]]:
        """
        Parse SVG content to extract nodes and connections.
        
        Args:
            svg_content: String content of the SVG file
            
        Returns:
            Tuple of (nodes_dict, connections_list)
            - nodes_dict: Dictionary mapping node IDs to node information
            - connections_list: List of connection dictionaries with 'from' and 'to' keys
        """
        try:
            # Parse the SVG XML
            root = ET.fromstring(svg_content)
        except ET.ParseError as e:
            raise ValueError(f"Invalid SVG file: {e}")
        
        # Extract nodes (text elements that represent inputs/outputs)
        nodes = self._extract_nodes(root)
        
        # Extract connections (lines and paths connecting nodes)
        connections = self._extract_connections(root, nodes)
        
        return nodes, connections
    
    def _extract_nodes(self, root: ET.Element) -> Dict[str, Dict]:
        """
        Extract nodes from SVG, identifying inputs and outputs.
        
        Args:
            root: Root element of the SVG XML tree
            
        Returns:
            Dictionary mapping node IDs to node information
        """
        nodes = {}
        
        # Find all text elements (these usually contain node labels)
        for text_elem in root.iter('{http://www.w3.org/2000/svg}text'):
            text_content = self._get_text_content(text_elem)
            
            if not text_content:
                continue
            
            # Get position
            x = float(text_elem.get('x', 0))
            y = float(text_elem.get('y', 0))
            
            # Determine node type based on label
            node_type = self._classify_node(text_content)
            
            if node_type in ['input', 'output']:
                node_id = text_content.strip()
                nodes[node_id] = {
                    'id': node_id,
                    'label': text_content.strip(),
                    'type': node_type,
                    'x': x,
                    'y': y,
                    'element': text_elem
                }
        
        # Also check for shapes with labels (rect, circle, ellipse with nearby text)
        nodes = self._enhance_nodes_with_shapes(root, nodes)
        
        # Apply position-based heuristics if we have few detected inputs/outputs
        nodes = self._apply_position_heuristics(nodes)
        
        return nodes
    
    def _get_text_content(self, text_elem: ET.Element) -> str:
        """
        Extract text content from a text element and its children.
        
        Args:
            text_elem: Text element from SVG
            
        Returns:
            Concatenated text content
        """
        texts = []
        
        # Get direct text
        if text_elem.text:
            texts.append(text_elem.text.strip())
        
        # Get text from tspan children
        for tspan in text_elem.findall('.//{http://www.w3.org/2000/svg}tspan'):
            if tspan.text:
                texts.append(tspan.text.strip())
        
        return ' '.join(texts)
    
    def _classify_node(self, label: str) -> str:
        """
        Classify a node as input, output, or intermediate based on its label.
        
        Args:
            label: Node label text
            
        Returns:
            Node type: 'input', 'output', or 'intermediate'
        """
        label_lower = label.lower().strip()
        label_clean = label.strip()
        
        # Skip very short labels or empty ones
        if len(label_clean) < 1:
            return 'intermediate'
        
        # Input patterns - broader matching
        input_patterns = [
            r'\binput',
            r'\bin_',
            r'\bin\d+',
            r'^<\s*\d+',  # Numbers with < like "<1", "<2"
            r'^\d+\s*$',  # Just numbers like "1", "2"
            r'_param',
            r'param_',
            r'^input',
            r'source',
            r'from',
            r'\binport\b',
        ]
        
        # Output patterns - broader matching
        output_patterns = [
            r'\boutput',
            r'\bout_',
            r'\bout\d+',
            r'output',
            r'result',
            r'destination',
            r'\boutport\b',
            r'to\b',
        ]
        
        # Logic/intermediate keywords to exclude
        intermediate_keywords = [
            'and', 'or', 'not', 'xor', 'nand', 'nor',
            'switch', 'mux', 'demux', 'logic',
            'gate', 'comparator', 'operator',
            'internal', 'temp', 'buffer',
        ]
        
        # Check if it's explicitly an intermediate node
        for keyword in intermediate_keywords:
            if keyword in label_lower:
                return 'intermediate'
        
        # Check for output first (more specific)
        for pattern in output_patterns:
            if re.search(pattern, label_lower):
                return 'output'
        
        # Check for input
        for pattern in input_patterns:
            if re.search(pattern, label_lower):
                return 'input'
        
        return 'intermediate'
    
    def _enhance_nodes_with_shapes(self, root: ET.Element, nodes: Dict) -> Dict:
        """
        Enhance node detection by considering shapes (rectangles, circles, etc.).
        
        Args:
            root: Root element of the SVG XML tree
            nodes: Existing nodes dictionary
            
        Returns:
            Enhanced nodes dictionary
        """
        # Find shapes that might represent nodes
        shape_tags = [
            '{http://www.w3.org/2000/svg}rect',
            '{http://www.w3.org/2000/svg}circle',
            '{http://www.w3.org/2000/svg}ellipse',
            '{http://www.w3.org/2000/svg}polygon'
        ]
        
        for shape_tag in shape_tags:
            for shape in root.iter(shape_tag):
                # Get shape position
                x, y = self._get_shape_position(shape, shape_tag)
                
                # Look for nearby text that might be a label
                for node_id, node_info in list(nodes.items()):
                    node_x, node_y = node_info['x'], node_info['y']
                    
                    # If text is near this shape, associate them
                    if abs(x - node_x) < 50 and abs(y - node_y) < 50:
                        node_info['shape'] = shape
                        node_info['shape_x'] = x
                        node_info['shape_y'] = y
        
        return nodes
    
    def _apply_position_heuristics(self, nodes: Dict) -> Dict:
        """
        Apply position-based heuristics to better classify nodes.
        Inputs are typically on the left side, outputs on the right side.
        
        Args:
            nodes: Existing nodes dictionary
            
        Returns:
            Enhanced nodes dictionary
        """
        if not nodes:
            return nodes
        
        # Get all x positions
        x_positions = [node['x'] for node in nodes.values()]
        if not x_positions:
            return nodes
        
        min_x = min(x_positions)
        max_x = max(x_positions)
        x_range = max_x - min_x
        
        if x_range == 0:
            return nodes
        
        # Count current inputs and outputs
        input_count = sum(1 for n in nodes.values() if n['type'] == 'input')
        output_count = sum(1 for n in nodes.values() if n['type'] == 'output')
        
        # If we have very few detected inputs/outputs, use position heuristics
        if input_count < 2 or output_count < 2:
            left_threshold = min_x + x_range * 0.3  # Left 30%
            right_threshold = max_x - x_range * 0.3  # Right 30%
            
            for node_id, node_info in nodes.items():
                if node_info['type'] == 'intermediate':
                    x = node_info['x']
                    label_lower = node_info['label'].lower()
                    
                    # Left side nodes are likely inputs
                    if x < left_threshold:
                        # Additional checks for numbers or simple labels
                        if (re.match(r'^<?[\d\s]+$', node_info['label']) or 
                            len(node_info['label']) < 15):
                            node_info['type'] = 'input'
                    
                    # Right side nodes are likely outputs
                    elif x > right_threshold:
                        if len(node_info['label']) < 20:
                            node_info['type'] = 'output'
        
        return nodes
    
    def _get_shape_position(self, shape: ET.Element, tag: str) -> Tuple[float, float]:
        """
        Get the center position of a shape.
        
        Args:
            shape: Shape element
            tag: Tag name of the shape
            
        Returns:
            Tuple of (x, y) coordinates
        """
        if tag == '{http://www.w3.org/2000/svg}rect':
            x = float(shape.get('x', 0))
            y = float(shape.get('y', 0))
            width = float(shape.get('width', 0))
            height = float(shape.get('height', 0))
            return x + width / 2, y + height / 2
        
        elif tag == '{http://www.w3.org/2000/svg}circle':
            cx = float(shape.get('cx', 0))
            cy = float(shape.get('cy', 0))
            return cx, cy
        
        elif tag == '{http://www.w3.org/2000/svg}ellipse':
            cx = float(shape.get('cx', 0))
            cy = float(shape.get('cy', 0))
            return cx, cy
        
        return 0, 0
    
    def _extract_connections(self, root: ET.Element, nodes: Dict) -> List[Dict]:
        """
        Extract connections (lines/paths) between nodes.
        
        Args:
            root: Root element of the SVG XML tree
            nodes: Dictionary of nodes
            
        Returns:
            List of connection dictionaries
        """
        connections = []
        
        # Find all lines
        for line in root.iter('{http://www.w3.org/2000/svg}line'):
            x1 = float(line.get('x1', 0))
            y1 = float(line.get('y1', 0))
            x2 = float(line.get('x2', 0))
            y2 = float(line.get('y2', 0))
            
            # Find nodes near the endpoints
            from_node = self._find_nearest_node(x1, y1, nodes)
            to_node = self._find_nearest_node(x2, y2, nodes)
            
            if from_node and to_node:
                connections.append({
                    'from': from_node,
                    'to': to_node,
                    'type': 'line'
                })
        
        # Find all paths (more complex connections)
        for path in root.iter('{http://www.w3.org/2000/svg}path'):
            d = path.get('d', '')
            if d:
                path_connections = self._parse_path_connections(d, nodes)
                connections.extend(path_connections)
        
        # Find polylines
        for polyline in root.iter('{http://www.w3.org/2000/svg}polyline'):
            points = polyline.get('points', '')
            if points:
                polyline_connections = self._parse_polyline_connections(points, nodes)
                connections.extend(polyline_connections)
        
        return connections
    
    def _find_nearest_node(self, x: float, y: float, nodes: Dict, 
                          max_distance: float = 50) -> str:
        """
        Find the nearest node to a given position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            nodes: Dictionary of nodes
            max_distance: Maximum distance to consider
            
        Returns:
            Node ID of the nearest node, or None
        """
        nearest_node = None
        min_distance = max_distance
        
        for node_id, node_info in nodes.items():
            # Try shape position first, then text position
            node_x = node_info.get('shape_x', node_info['x'])
            node_y = node_info.get('shape_y', node_info['y'])
            
            distance = ((x - node_x) ** 2 + (y - node_y) ** 2) ** 0.5
            
            if distance < min_distance:
                min_distance = distance
                nearest_node = node_id
        
        return nearest_node
    
    def _parse_path_connections(self, d: str, nodes: Dict) -> List[Dict]:
        """
        Parse SVG path data to extract connections.
        
        Args:
            d: Path data string
            nodes: Dictionary of nodes
            
        Returns:
            List of connection dictionaries
        """
        connections = []
        
        # Extract all coordinate pairs from path data
        # Look for M (move to), L (line to), H (horizontal), V (vertical), C (curve) commands
        # More comprehensive regex to catch various path formats
        coords = re.findall(r'[MLHVCSQTAZ]\s*([-\d.]+)[\s,]+([-\d.]+)', d, re.IGNORECASE)
        
        if not coords and 'M' in d.upper():
            # Try alternative parsing for simpler paths
            numbers = re.findall(r'[-\d.]+', d)
            if len(numbers) >= 4:
                coords = [(numbers[0], numbers[1]), (numbers[-2], numbers[-1])]
        
        if len(coords) >= 2:
            # Get start and end points
            x1, y1 = float(coords[0][0]), float(coords[0][1])
            x2, y2 = float(coords[-1][0]), float(coords[-1][1])
            
            from_node = self._find_nearest_node(x1, y1, nodes)
            to_node = self._find_nearest_node(x2, y2, nodes)
            
            if from_node and to_node and from_node != to_node:
                connections.append({
                    'from': from_node,
                    'to': to_node,
                    'type': 'path'
                })
        
        return connections
    
    def _parse_polyline_connections(self, points: str, nodes: Dict) -> List[Dict]:
        """
        Parse polyline points to extract connections.
        
        Args:
            points: Polyline points string
            nodes: Dictionary of nodes
            
        Returns:
            List of connection dictionaries
        """
        connections = []
        
        # Parse points
        coords = re.findall(r'([\d.]+)[,\s]+([\d.]+)', points)
        
        if len(coords) >= 2:
            # Get start and end points
            x1, y1 = float(coords[0][0]), float(coords[0][1])
            x2, y2 = float(coords[-1][0]), float(coords[-1][1])
            
            from_node = self._find_nearest_node(x1, y1, nodes)
            to_node = self._find_nearest_node(x2, y2, nodes)
            
            if from_node and to_node:
                connections.append({
                    'from': from_node,
                    'to': to_node,
                    'type': 'polyline'
                })
        
        return connections

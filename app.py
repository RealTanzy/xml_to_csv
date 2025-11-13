"""
Streamlit application for processing SVG logic flow diagrams.
Extracts direct input-to-output node mappings from SVG files.
"""

import streamlit as st
import pandas as pd
from io import BytesIO
from svg_parser import SVGParser
from graph_analyzer import GraphAnalyzer
from visualizer import NetworkVisualizer


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="SVG Logic Flow Analyzer",
        page_icon="🔄",
        layout="wide"
    )
    
    st.title("SVG Logic Flow Diagram Analyzer")
    st.markdown("""
    Upload an SVG file containing a logic flow diagram to extract direct 
    input-to-output node mappings, ignoring intermediate logic blocks.
    """)
    
    # File upload section
    uploaded_file = st.file_uploader(
        "Upload SVG File",
        type=['svg'],
        help="Select an SVG file containing your logic flow diagram"
    )
    
    if uploaded_file is not None:
        try:
            # Read SVG content
            svg_content = uploaded_file.read().decode('utf-8')
            
            # Display the uploaded SVG
            with st.expander("View Uploaded SVG", expanded=False):
                st.components.v1.html(svg_content, height=600, scrolling=True)
            
            # Parse SVG and analyze
            with st.spinner("Processing SVG file..."):
                # Parse the SVG to extract nodes and connections
                parser = SVGParser()
                nodes, connections = parser.parse_svg(svg_content)
                
                # Show what was detected
                input_nodes = [n for n in nodes.values() if n['type'] == 'input']
                output_nodes = [n for n in nodes.values() if n['type'] == 'output']
                
                st.success(f"✓ Found {len(nodes)} total nodes: {len(input_nodes)} inputs, {len(output_nodes)} outputs, {len(connections)} connections")
                
                # Show detected nodes for debugging
                with st.expander("🔍 Detected Nodes", expanded=True):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**Input Nodes:**")
                        if input_nodes:
                            for node in input_nodes:
                                st.write(f"• {node['label']}")
                        else:
                            st.warning("No input nodes detected")
                    
                    with col2:
                        st.write("**Output Nodes:**")
                        if output_nodes:
                            for node in output_nodes:
                                st.write(f"• {node['label']}")
                        else:
                            st.warning("No output nodes detected")
                
                # Show connection info
                st.info(f"📡 Found {len(connections)} connections between nodes")
                
                # Analyze the graph to find input-to-output mappings
                analyzer = GraphAnalyzer(nodes, connections)
                mappings = analyzer.find_input_output_mappings()
                
                # If no mappings found through graph analysis, create simple pairings
                if not mappings and input_nodes and output_nodes:
                    st.warning("No direct path connections found. Creating all possible input-output pairs.")
                    # Create all combinations of inputs and outputs
                    mappings = []
                    for output_node in output_nodes:
                        for input_node in input_nodes:
                            mappings.append((output_node['label'], input_node['label']))
                
                # Always create Excel file with all available data
                excel_buffer = BytesIO()
                with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                    # Sheet 1: Input-Output Mappings
                    if mappings:
                        df_mappings = pd.DataFrame(mappings, columns=['Output Column', 'Input Column'])
                        df_mappings.to_excel(writer, index=False, sheet_name='Input-Output Mappings')
                    else:
                        # Create empty sheet with headers
                        df_mappings = pd.DataFrame(columns=['Output Column', 'Input Column'])
                        df_mappings.to_excel(writer, index=False, sheet_name='Input-Output Mappings')
                    
                    # Sheet 2: All Detected Nodes
                    df_nodes = pd.DataFrame([
                        {
                            'Node Label': n['label'],
                            'Node Type': n['type'],
                            'X Position': round(n['x'], 2),
                            'Y Position': round(n['y'], 2)
                        }
                        for n in nodes.values()
                    ])
                    df_nodes.to_excel(writer, index=False, sheet_name='Detected Nodes')
                    
                    # Sheet 3: Connections
                    if connections:
                        df_connections = pd.DataFrame(connections)
                        df_connections.to_excel(writer, index=False, sheet_name='Connections')
                
                excel_buffer.seek(0)
                
                if mappings:
                    # Create DataFrame for display
                    df = pd.DataFrame(mappings, columns=['Output Column', 'Input Column'])
                    
                    # Display results
                    st.subheader("📊 Direct Input-to-Output Mappings")
                    st.dataframe(df, use_container_width=True)
                    
                    # Statistics
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Mappings", len(df))
                    with col2:
                        st.metric("Unique Outputs", df['Output Column'].nunique())
                    with col3:
                        st.metric("Unique Inputs", df['Input Column'].nunique())
                    
                    # Visualization Section
                    st.subheader("🔗 Network Visualizations")
                    
                    viz = NetworkVisualizer(nodes, connections)
                    
                    # Create tabs for different visualizations
                    viz_tab1, viz_tab2 = st.tabs(["Input-Output Mind Map", "Full Flow Diagram"])
                    
                    with viz_tab1:
                        st.markdown("**Simplified view showing only input-to-output connections**")
                        mindmap_fig = viz.create_input_output_map(mappings)
                        st.plotly_chart(mindmap_fig, use_container_width=True)
                    
                    with viz_tab2:
                        st.markdown("**Complete view including all intermediate nodes and logic blocks**")
                        flow_fig = viz.create_flow_diagram()
                        st.plotly_chart(flow_fig, use_container_width=True)
                    
                    # Export to Excel
                    st.subheader("💾 Download Results")
                    st.download_button(
                        label="📥 Download Excel File",
                        data=excel_buffer,
                        file_name="svg_input_output_mappings.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        help="Excel file contains: Input-Output Mappings, Detected Nodes, and Connections"
                    )
                    
                    # Optional: Show debug information
                    with st.expander("🔧 All Detected Nodes (Debug)", expanded=False):
                        st.write("**All Nodes with Classifications:**")
                        debug_df = pd.DataFrame([
                            {
                                'Label': n['label'],
                                'Type': n['type'],
                                'X': round(n['x'], 1),
                                'Y': round(n['y'], 1)
                            }
                            for n in nodes.values()
                        ])
                        st.dataframe(debug_df, use_container_width=True)
                        st.write("**Raw Connections:**")
                        st.json(connections)
                else:
                    st.warning("⚠️ No input-to-output mappings found in the SVG file.")
                    st.info("The Excel file still contains all detected nodes and connections for your review.")
                    
                    # Still provide download even without mappings
                    st.subheader("💾 Download Results")
                    st.download_button(
                        label="📥 Download Excel File (Nodes & Connections)",
                        data=excel_buffer,
                        file_name="svg_detected_nodes.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        help="Excel file contains: Detected Nodes and Connections"
                    )
        
        except Exception as e:
            st.error(f"❌ Error processing SVG file: {str(e)}")
            with st.expander("View Error Details"):
                st.exception(e)
    
    else:
        # Instructions when no file is uploaded
        st.info("👆 Please upload an SVG file to begin analysis")
        
        with st.expander("ℹ️ How it works"):
            st.markdown("""
            ### Processing Steps:
            1. **Upload** your SVG logic flow diagram
            2. **Parse** the SVG to identify nodes and connections
            3. **Analyze** the graph to trace paths from inputs to outputs
            4. **Extract** direct mappings, ignoring intermediate logic blocks
            5. **Download** results as an Excel file
            
            ### Expected SVG Structure:
            - Input nodes: Labels containing "input", "in_", or similar patterns
            - Output nodes: Labels containing "output", "out_", or similar patterns
            - Connections: Lines/paths connecting nodes
            """)


if __name__ == "__main__":
    main()

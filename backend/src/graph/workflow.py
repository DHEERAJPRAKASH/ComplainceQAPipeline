'''
This module defines the DAG (Directed Acyclic Graph) for the compliance QA pipeline that orchestrates
the video indexing, compliance checking, and audit processes.

It connects the nodes using the StateGraph class from langgraph.

START -> index_video_node -> audit_content_node -> END
'''

from langgraph.graph import StateGraph, END
from backend.src.graph.state import VideoAuditState
from backend.src.graph.nodes import (
    index_video_node,
    audit_content_node
)

def create_graph():
    # Create the graph
    workflow = StateGraph(VideoAuditState)

    # Add nodes
    workflow.add_node("indexer", index_video_node)
    workflow.add_node("auditor", audit_content_node)

    # Set entry point
    workflow.set_entry_point("indexer")

    # Add edges
    workflow.add_edge("indexer", "auditor")
    workflow.add_edge("auditor", END)

    # Compile the graph
    graph = workflow.compile()

    return graph

app = create_graph()

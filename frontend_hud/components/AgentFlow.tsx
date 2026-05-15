"use client";

import { useMemo } from "react";
import ReactFlow, { Background, Controls, Edge, Node } from "reactflow";
import "reactflow/dist/style.css";

export function AgentFlow() {
  const nodes = useMemo<Node[]>(
    () => [
      { id: "master", position: { x: 60, y: 120 }, data: { label: "Master Agent" }, style: nodeStyle("#4ce7ff") },
      { id: "plan", position: { x: 280, y: 20 }, data: { label: "Planning Agent" }, style: nodeStyle("#5fffd7") },
      { id: "retrieval", position: { x: 280, y: 120 }, data: { label: "Retrieval Agent" }, style: nodeStyle("#5fffd7") },
      { id: "reason", position: { x: 280, y: 220 }, data: { label: "Reasoning Agent" }, style: nodeStyle("#5fffd7") },
      { id: "verify", position: { x: 500, y: 120 }, data: { label: "Verification Agent" }, style: nodeStyle("#ffb14d") }
    ],
    []
  );

  const edges = useMemo<Edge[]>(
    () => [
      edge("e1", "master", "plan"),
      edge("e2", "master", "retrieval"),
      edge("e3", "master", "reason"),
      edge("e4", "plan", "verify"),
      edge("e5", "retrieval", "verify"),
      edge("e6", "reason", "verify")
    ],
    []
  );

  return (
    <div className="panel h-72 w-full">
      <ReactFlow nodes={nodes} edges={edges} fitView proOptions={{ hideAttribution: true }}>
        <Background color="#295575" gap={18} />
        <Controls />
      </ReactFlow>
    </div>
  );
}

function nodeStyle(color: string) {
  return {
    background: "rgba(12, 41, 68, 0.85)",
    color: "#d4f8ff",
    border: `1px solid ${color}`,
    borderRadius: "12px",
    fontFamily: "Orbitron, sans-serif"
  };
}

function edge(id: string, source: string, target: string): Edge {
  return { id, source, target, animated: true, style: { stroke: "#4ce7ff" } };
}

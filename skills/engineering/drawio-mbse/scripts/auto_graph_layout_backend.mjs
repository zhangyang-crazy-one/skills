#!/usr/bin/env node
import { readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));

function parseArgs(argv) {
  const args = {};
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (!arg.startsWith("--")) { throw new Error(`Unexpected positional argument: ${arg}`); }
    const key = arg.slice(2);
    const value = argv[index + 1];
    if (value === undefined || value.startsWith("--")) { throw new Error(`Missing value for --${key}`); }
    args[key] = value; index += 1;
  }
  for (const key of ["inventory", "layout-plan", "json-out"]) {
    if (!args[key]) { throw new Error(`Missing required --${key}`); }
  }
  return args;
}

async function loadAutoGraph() {
  const override = process.env.DRAWIO_MBSE_AUTO_GRAPH_MODULE;
  if (override) { return import(pathToFileURL(resolve(override)).href); }
  try { return await import("@crazyhappyone/auto-graph"); }
  catch (error) { throw new Error(`auto-graph backend requires @crazyhappyone/auto-graph. Import failed: ${error instanceof Error ? error.message : String(error)}`); }
}

async function loadJson(path) { return JSON.parse(await readFile(path, "utf8")); }

function byId(items) { return new Map(items.filter((item) => item?.id).map((item) => [String(item.id), item])); }

function pageKey(page) { return String(page.id ?? page.name); }

function normalizeBox(item, defaultParent = "1") {
  const out = {
    id: String(item.id), label: item.label ?? item.text ?? "",
    parent: item.parent ?? defaultParent,
    x: Number(item.x ?? 0), y: Number(item.y ?? 0),
    width: Number(item.width ?? 120), height: Number(item.height ?? 60),
  };
  for (const key of ["kind","role","styleRole","detail","startSize","ports","text","align","spacingLeft","labelMode","title","columns","rows","cells","headers","traceabilityIds","render_policy","renderPolicy"]) {
    if (item[key] !== undefined) { out[key] = item[key]; }
  }
  return out;
}

function normalizeEvidence(item) {
  return normalizeBox({
    ...item,
    label: item.label ?? item.title ?? "",
    role: item.role ?? "evidence",
    styleRole: item.styleRole ?? item.role ?? "evidence",
  });
}

function graphDirection(page) {
  const kind = String(page.kind ?? "").toLowerCase();
  if (kind.includes("sequence") || kind.includes("swimlane")) { return "TB"; }
  const direction = String(page.designBrief?.primaryReadingDirection ?? "").toLowerCase();
  if (direction === "top_to_bottom") { return "TB"; }
  return "LR";
}

function labelForNode(item) {
  const text = String(item.label ?? item.text ?? item.id);
  return { text, maxWidth: Math.max(40, Number(item.width ?? 120) - 16) };
}

function normalizeSide(value) {
  const side = String(value ?? "").toLowerCase();
  return ["top", "right", "bottom", "left"].includes(side) ? side : undefined;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const autoGraph = await loadAutoGraph();
  const inventory = await loadJson(args["inventory"]);
  const plan = await loadJson(args["layout-plan"]);
  const pages = plan.pages ?? [];
  const invPages = inventory.pages ?? [];
  const invById = byId(invPages);
  const outPages = [];
  for (const page of pages) {
    const invPage = invById.get(pageKey(page)) ?? {};
    const containerMap = byId(page.containers ?? page.lanes ?? []);
    const invPageMap = byId(invPage.nodes ?? []);
    const nodes = (page.nodes ?? []).map((item) => {
      const inv = invPageMap.get(String(item.id));
      const normalized = normalizeBox({ ...inv, ...item });
      const parent = containerMap.get(String(normalized.parent));
      if (parent) {
        normalized.x += Number(parent.x ?? 0);
        normalized.y += Number(parent.y ?? 0);
      }
      return normalized;
    });
    const evidenceRegions = (page.evidenceRegions ?? []).map(normalizeEvidence);
    const graphBoxes = [...nodes, ...evidenceRegions];
    const nodeMap = byId(nodes);
    const edges = (page.edges ?? invPage.edges ?? []).filter((edge) => nodeMap.has(String(edge.source)) && nodeMap.has(String(edge.target)));
    const diagram = {
      id: String(page.id ?? page.name ?? "page"), title: page.name, direction: graphDirection(page),
      nodes: graphBoxes.map((node) => ({
        id: String(node.id), label: labelForNode(node), shape: "rounded-rectangle",
        size: { width: Math.max(40, Number(node.width ?? 120)), height: Math.max(28, Number(node.height ?? 60)) },
        padding: { top: 8, right: 10, bottom: 8, left: 10 },
        metadata: { drawioParent: node.parent ?? "1", styleRole: node.styleRole ?? node.role ?? "node" },
      })),
      edges: edges.map((edge) => {
        const sourceNode = nodeMap.get(String(edge.source));
        const targetNode = nodeMap.get(String(edge.target));
        let sourceAnchor = normalizeSide(edge.sourceSide ?? edge.sourcePort ?? edge.sourceAnchorSide);
        let targetAnchor = normalizeSide(edge.targetSide ?? edge.targetPort ?? edge.targetAnchorSide);

        if (!sourceAnchor && !targetAnchor && page.kind === "la_layered_components" && sourceNode && targetNode) {
          const sy = sourceNode.y;
          const sh = sourceNode.height;
          const sx = sourceNode.x;

          const ty = targetNode.y;
          const th = targetNode.height;
          const tx = targetNode.x;

          // Vertical relationship (cross-layer flow)
          const isSourceWayAbove = (sy + sh + 20 < ty);
          const isTargetWayAbove = (ty + th + 20 < sy);

          if (isSourceWayAbove) {
            sourceAnchor = "bottom";
            targetAnchor = "top";
          } else if (isTargetWayAbove) {
            sourceAnchor = "top";
            targetAnchor = "bottom";
          } else {
            // Same layer or close Y relationship
            const isLongRange = Math.abs(sx - tx) > 250;
            if (isLongRange) {
              sourceAnchor = "bottom";
              targetAnchor = "bottom";
            } else {
              if (sx < tx) {
                sourceAnchor = "right";
                targetAnchor = "left";
              } else {
                sourceAnchor = "left";
                targetAnchor = "right";
              }
            }
          }
        }

        return {
          id: String(edge.id ?? `${edge.source}-${edge.target}`),
          source: { nodeId: String(edge.source), ...(sourceAnchor ? { anchor: sourceAnchor } : {}) },
          target: { nodeId: String(edge.target), ...(targetAnchor ? { anchor: targetAnchor } : {}) },
          ...(edge.label ? { label: { text: String(edge.label) } } : {}),
          ...(edge.dashed || edge.kind === "signal_flow" ? { style: "dashed", arrowhead: "hollowTriangle" } : {}),
        };
      }),
      groups: [],
      constraints: graphBoxes.filter((node) => node.x !== 0 && node.y !== 0).map((node) => ({ kind: "exact-position", targetId: String(node.id), position: { x: Number(node.x), y: Number(node.y) } })),
      diagnostics: [],
      metadata: { routeKind: "orthogonal", portShifting: { enabled: true, spacing: 24 } },
    };
    const solved = autoGraph.solveDiagram(diagram, { routeKind: "orthogonal", obstacleMargin: 12, portShifting: { enabled: true, spacing: 24 } });
    const errors = solved.diagnostics.filter((d) => d.severity === "error");
    if (errors.length > 0) { throw new Error(`auto-graph failed for page ${page.name ?? page.id}: ${JSON.stringify(errors)}`); }
    const solvedNodes = byId(solved.nodes);
    const sNodes = (page.nodes ?? []).map((node) => {
      const orig = normalizeBox(node); const s = solvedNodes.get(String(node.id));
      const box = s?.box ?? orig;
      return { ...orig, x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width), height: Math.round(box.height) };
    });
    const sEvidenceRegions = evidenceRegions.map((region) => {
      const s = solvedNodes.get(String(region.id));
      const box = s?.box ?? region;
      return { ...region, x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width), height: Math.round(box.height) };
    });
    const solvedEdges = byId(solved.edges);
    const sNodeMap = byId(sNodes);

    // Group connections by nodeId and side to prevent port constraint overlaps
    const connections = [];
    for (const edge of (page.edges ?? [])) {
      const edgeId = String(edge.id ?? `${edge.source}-${edge.target}`);
      // Skip connection grouping if the edge already has manually defined points in the input
      if (edge.points && edge.points.length > 0) {
        continue;
      }
      const sEdge = solvedEdges.get(edgeId);
      if (sEdge && sEdge.points && sEdge.points.length >= 2) {
        const pts = sEdge.points;
        const first = pts[0];
        const last = pts[pts.length - 1];

        const srcNode = sNodeMap.get(String(edge.source));
        const tgtNode = sNodeMap.get(String(edge.target));

        if (srcNode) {
          let side = "right";
          const dx = first.x - srcNode.x;
          const dy = first.y - srcNode.y;
          if (Math.abs(dx) < 2) side = "left";
          else if (Math.abs(dx - srcNode.width) < 2) side = "right";
          else if (Math.abs(dy) < 2) side = "top";
          else if (Math.abs(dy - srcNode.height) < 2) side = "bottom";
          connections.push({ edgeId, isSource: true, nodeId: srcNode.id, side, pt: first });
        }

        if (tgtNode) {
          let side = "left";
          const dx = last.x - tgtNode.x;
          const dy = last.y - tgtNode.y;
          if (Math.abs(dx) < 2) side = "left";
          else if (Math.abs(dx - tgtNode.width) < 2) side = "right";
          else if (Math.abs(dy) < 2) side = "top";
          else if (Math.abs(dy - tgtNode.height) < 2) side = "bottom";
          connections.push({ edgeId, isSource: false, nodeId: tgtNode.id, side, pt: last });
        }
      }
    }

    const grouped = {};
    for (const conn of connections) {
      const key = `${conn.nodeId}:${conn.side}`;
      if (!grouped[key]) grouped[key] = [];
      grouped[key].push(conn);
    }

    for (const key of Object.keys(grouped)) {
      const conns = grouped[key];
      const side = conns[0].side;
      if (side === "left" || side === "right") {
        conns.sort((a, b) => a.pt.y - b.pt.y);
      } else {
        conns.sort((a, b) => a.pt.x - b.pt.x);
      }
    }

    const anchorMap = new Map();
    for (const key of Object.keys(grouped)) {
      const conns = grouped[key];
      const count = conns.length;
      const side = conns[0].side;
      for (let idx = 0; idx < count; idx++) {
        const conn = conns[idx];
        let slot = 0.5;
        if (count > 1) {
          slot = 0.2 + (0.6 * idx) / (count - 1);
        }

        let ax = 0.5, ay = 0.5;
        if (side === "left") {
          ax = 0; ay = slot;
        } else if (side === "right") {
          ax = 1; ay = slot;
        } else if (side === "top") {
          ax = slot; ay = 0;
        } else if (side === "bottom") {
          ax = slot; ay = 1;
        }
        anchorMap.set(`${conn.edgeId}:${conn.isSource}`, { x: Math.round(ax * 1000) / 1000, y: Math.round(ay * 1000) / 1000 });
      }
    }

    const sEdges = (page.edges ?? []).map((edge) => {
      // Preserve manually defined points if already present in the input edge
      if (edge.points && edge.points.length > 0) {
        return edge;
      }
      const edgeId = String(edge.id ?? `${edge.source}-${edge.target}`);
      const sEdge = solvedEdges.get(edgeId);
      const outEdge = { ...edge };
      if (sEdge && sEdge.points && sEdge.points.length >= 2) {
        const pts = sEdge.points;
        const srcAnchor = anchorMap.get(`${edgeId}:true`);
        const tgtAnchor = anchorMap.get(`${edgeId}:false`);
        if (srcAnchor) outEdge.sourceAnchor = srcAnchor;
        if (tgtAnchor) outEdge.targetAnchor = tgtAnchor;

        if (pts.length > 2) {
          outEdge.points = pts.slice(1, -1).map((p) => [Math.round(p.x * 100) / 100, Math.round(p.y * 100) / 100]);
        } else {
          outEdge.points = [];
        }
      }
      return outEdge;
    });
    const finalAnchors = [];
    for (const edge of sEdges) {
      if (edge.sourceAnchor) {
        const side = edge.sourceAnchor.x === 0 ? "left" : edge.sourceAnchor.x === 1 ? "right" : edge.sourceAnchor.y === 0 ? "top" : "bottom";
        finalAnchors.push({ edge, field: "sourceAnchor", nodeId: String(edge.source), side });
      }
      if (edge.targetAnchor) {
        const side = edge.targetAnchor.x === 0 ? "left" : edge.targetAnchor.x === 1 ? "right" : edge.targetAnchor.y === 0 ? "top" : "bottom";
        finalAnchors.push({ edge, field: "targetAnchor", nodeId: String(edge.target), side });
      }
    }
    const finalGroups = {};
    for (const item of finalAnchors) {
      const key = `${item.nodeId}:${item.side}`;
      if (!finalGroups[key]) finalGroups[key] = [];
      finalGroups[key].push(item);
    }
    for (const group of Object.values(finalGroups)) {
      if (group.length < 2) continue;
      group.sort((a, b) => String(a.edge.id).localeCompare(String(b.edge.id)));
      for (let index = 0; index < group.length; index += 1) {
        const item = group[index];
        const slot = 0.2 + (0.6 * index) / (group.length - 1);
        if (item.side === "left") item.edge[item.field] = { x: 0, y: Math.round(slot * 1000) / 1000 };
        else if (item.side === "right") item.edge[item.field] = { x: 1, y: Math.round(slot * 1000) / 1000 };
        else if (item.side === "top") item.edge[item.field] = { x: Math.round(slot * 1000) / 1000, y: 0 };
        else item.edge[item.field] = { x: Math.round(slot * 1000) / 1000, y: 1 };
      }
    }
    const semanticNodeIds = new Set(sNodes.map((node) => String(node.id)));
    const semanticEdgeIds = new Set(sEdges.map((edge) => String(edge.id)));
    const textAnnotations = (solved.textAnnotations ?? []).filter((annotation) => {
      const ownerId = String(annotation.ownerId ?? "");
      if (annotation.surfaceKind === "node-label") { return semanticNodeIds.has(ownerId); }
      if (annotation.surfaceKind === "edge-label") { return semanticEdgeIds.has(ownerId); }
      return false;
    });
    outPages.push({
      id: page.id,
      name: page.name,
      kind: page.kind,
      page: page.page,
      containers: page.containers ?? page.lanes ?? [],
      nodes: sNodes,
      edges: sEdges,
      notes: (page.notes ?? []).map(normalizeBox),
      evidenceRegions: sEvidenceRegions,
      textAnnotations,
      diagnostics: solved.diagnostics ?? [],
      legend: page.legend,
    });
  }
  await writeFile(args["json-out"], JSON.stringify({ pages: outPages }, null, 2));
  console.log("resolved layout written:", args["json-out"]);
}
main().catch((e) => { console.error(e.message); process.exit(2); });

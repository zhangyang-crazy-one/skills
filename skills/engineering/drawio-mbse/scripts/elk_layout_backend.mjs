#!/usr/bin/env node
import fs from "node:fs";
import process from "node:process";
import ELK from "elkjs/lib/elk.bundled.js";

const inputPath = process.argv[2];
const outputPath = process.argv[3];

if (!inputPath || !outputPath) {
  console.error("Usage: elk_layout_backend.mjs <elk-input.json> <elk-output.json>");
  process.exit(2);
}

const graph = JSON.parse(fs.readFileSync(inputPath, "utf8"));
const elk = new ELK({
  defaultLayoutOptions: {
    "elk.algorithm": "layered",
    "elk.direction": "RIGHT",
    "elk.edgeRouting": "ORTHOGONAL",
    "elk.hierarchyHandling": "INCLUDE_CHILDREN",
    "elk.layered.nodePlacement.strategy": "BRANDES_KOEPF",
    "elk.layered.crossingMinimization.strategy": "LAYER_SWEEP",
    "elk.layered.cycleBreaking.strategy": "GREEDY",
    "elk.spacing.nodeNode": "60",
    "elk.spacing.edgeNode": "24",
    "elk.layered.spacing.nodeNodeBetweenLayers": "90",
    "elk.spacing.edgeEdge": "16"
  }
});

try {
  const result = await elk.layout(graph);
  fs.writeFileSync(outputPath, JSON.stringify(result, null, 2) + "\n", "utf8");
} catch (error) {
  console.error(error?.stack || String(error));
  process.exit(2);
}

// VerseNet - Arc Diagram
// Cross-reference visualization using D3.js
// Inspired by viz.bible (Chris Harrison & Christoph Römhild, 2007)

const WIDTH = 1200;
const HEIGHT = 400;
const BASE_Y = 320;
const PADDING = 40;

// TODO: fetch data from Neo4j API or preloaded JSON
// Expected format: [{ from: "Gen.1.1", to: "Rev.22.21", votes: 40 }, ...]
let crossRefs = [];

// TODO: fetch book list from Neo4j
// Expected format: [{ id: "Gen", title: "Genesis", chapterCount: 50, bookOrder: 1 }, ...]
let books = [];

const svg = d3.select("#arc-diagram")
  .append("svg")
  .attr("width", WIDTH)
  .attr("height", HEIGHT);

function drawBaseline() {
  // Draw book segments along the baseline
}

function drawArcs() {
  // Draw cross-reference arcs
}

function init() {
  drawBaseline();
  drawArcs();
}

init();

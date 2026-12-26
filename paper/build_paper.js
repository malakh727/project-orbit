// Builds the first draft of the research paper as a Word document.
//
//     cd paper && npm install && node build_paper.js [output.docx]      (default: research-paper.docx)
//
// The text lives in content.js. Once you have edited the Word file by hand, do not run this again
// with the default name: it would overwrite your edits.
const fs = require("fs");
const path = require("path");
const {
  AlignmentType, BorderStyle, Document, Footer, ImageRun, LevelFormat, Packer, PageNumber, Paragraph, ShadingType,
  TabStopType, Table, TableCell, TableRow, TextRun, WidthType,
  ExternalHyperlink,
} = require("docx");
const JSZip = require("jszip");
const { title, authorLines, abstract, keywords, blocks, references } = require("./content.js");

const REPO = path.resolve(__dirname, "..");
const FONT = "Times New Roman";
const BODY = 22, SMALL = 18, CAPTION = 19, REFERENCE = 19;      // font sizes in half-points
const TEXT_WIDTH = 9360;                                        // US Letter with 1-inch margins, in twentieths of a point

// ---- citations: numbered in order of first appearance ----------------------------------------
const CITE = /\[@([^\]]+)\]/g;
const order = [];
function scan(text) {
  for (const match of String(text).matchAll(CITE)) {
    for (const key of match[1].split(";").map((k) => k.trim().replace(/^@/, ""))) {
      if (!(key in references)) throw new Error(`unknown reference key: ${key}`);
      if (!order.includes(key)) order.push(key);
    }
  }
}
function textsOf(block) {
  if (block.p) return [block.p];
  if (block.bullets || block.numbered) return block.bullets || block.numbered;
  if (block.table) return [block.table.caption, ...block.table.head, ...block.table.rows.flat(), block.table.note || ""];
  if (block.figure) return [block.figure.caption];
  return [];
}
[abstract, ...blocks.flatMap(textsOf)].forEach(scan);
const unused = Object.keys(references).filter((key) => !order.includes(key));
if (unused.length) throw new Error(`references never cited: ${unused.join(", ")}`);

function citation(keys) {
  const numbers = keys.map((key) => order.indexOf(key) + 1).sort((a, b) => a - b);
  const parts = [];
  for (let i = 0; i < numbers.length;) {
    let j = i;
    while (j + 1 < numbers.length && numbers[j + 1] === numbers[j] + 1) j += 1;
    if (j - i >= 2) parts.push(`[${numbers[i]}]–[${numbers[j]}]`);
    else for (let k = i; k <= j; k += 1) parts.push(`[${numbers[k]}]`);
    i = j + 1;
  }
  return parts.join(", ");
}

// ---- inline markup -> runs --------------------------------------------------------------------
const TOKEN = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\^\{[^}]+\}|_\{[^}]+\}|\{\{[^}]+\}\}|\[@[^\]]+\]|https?:\/\/[^\s]*[^\s.,;)])/g;
function runs(text, base = {}) {
  const style = { font: FONT, size: BODY, ...base };
  return String(text).split(TOKEN).filter((part) => part !== "").map((part) => {
    if (part.startsWith("**")) return new TextRun({ ...style, text: part.slice(2, -2), bold: true });
    if (part.startsWith("*")) return new TextRun({ ...style, text: part.slice(1, -1), italics: true });
    if (part.startsWith("`")) return new TextRun({ ...style, text: part.slice(1, -1), font: "Courier New", size: style.size - 2 });
    if (part.startsWith("^{")) return new TextRun({ ...style, text: part.slice(2, -1), superScript: true });
    if (part.startsWith("_{")) return new TextRun({ ...style, text: part.slice(2, -1), subScript: true });
    if (part.startsWith("{{")) return new TextRun({ ...style, text: `[${part.slice(2, -2)}]`,
                                                         shading: { type: ShadingType.CLEAR, fill: "FFFF00", color: "auto" } });
    if (/^https?:\/\//.test(part)) return new ExternalHyperlink({ link: part, children: [new TextRun({ ...style, text: part })] });
    if (part.startsWith("[@")) return new TextRun({ ...style, text: citation(part.slice(1, -1).split(";").map((k) => k.trim().replace(/^@/, ""))) });
    return new TextRun({ ...style, text: part });
  });
}

// ---- block renderers ---------------------------------------------------------------------------
const body = (text, extra = {}) => new Paragraph({
  children: runs(text), alignment: AlignmentType.JUSTIFIED, spacing: { after: 110, line: 252 }, ...extra,
});

let tableCount = 0, figureCount = 0, listCount = 0;

function heading(text, level) {
  return new Paragraph({
    children: [new TextRun({ text, font: FONT, size: level === 1 ? 24 : BODY, bold: true, italics: level === 2 })],
    spacing: { before: level === 1 ? 220 : 140, after: level === 1 ? 100 : 70 }, keepNext: true,
    outlineLevel: level - 1,
  });
}

function list(items, numbered) {
  listCount += 1;
  return items.map((item) => new Paragraph({
    children: runs(item), alignment: AlignmentType.JUSTIFIED, spacing: { after: 70, line: 252 },
    numbering: { reference: numbered ? "numbers" : "bullets", level: 0, instance: listCount },
  }));
}

function equation({ eq, number }) {
  return new Paragraph({
    children: [new TextRun({ text: "\t", font: FONT, size: BODY }), ...runs(eq),
               new TextRun({ text: `\t(${number})`, font: FONT, size: BODY })],
    tabStops: [{ type: TabStopType.CENTER, position: TEXT_WIDTH / 2 }, { type: TabStopType.RIGHT, position: TEXT_WIDTH }],
    spacing: { before: 40, after: 110 },
  });
}

const RULE = { style: BorderStyle.SINGLE, size: 8, color: "000000" };
const THIN = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const NONE = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const ALIGN = { left: AlignmentType.LEFT, center: AlignmentType.CENTER, right: AlignmentType.RIGHT };

function table({ caption, widths, head, rows, align = [], note }) {
  tableCount += 1;
  if (widths.reduce((a, b) => a + b, 0) !== TEXT_WIDTH) throw new Error(`table ${tableCount}: widths must sum to ${TEXT_WIDTH}`);
  const cell = (text, column, { header = false, last = false } = {}) => new TableCell({
    width: { size: widths[column], type: WidthType.DXA },
    margins: { top: 45, bottom: 45, left: 70, right: 70 },
    shading: { type: ShadingType.CLEAR, fill: "FFFFFF", color: "auto" },
    borders: { top: header ? RULE : NONE, bottom: header ? THIN : last ? RULE : NONE, left: NONE, right: NONE },
    // keepNext on every row but the last keeps the whole table on one page
    children: [new Paragraph({ children: runs(text, { size: SMALL, bold: header }), keepNext: !last,
                               alignment: ALIGN[align[column] || "left"], spacing: { after: 0, line: 216 } })],
  });
  const out = [
    new Paragraph({
      children: [new TextRun({ text: `Table ${tableCount}. `, font: FONT, size: CAPTION, bold: true }), ...runs(caption, { size: CAPTION })],
      alignment: AlignmentType.CENTER, spacing: { before: 150, after: 70 }, keepNext: true,
    }),
    new Table({
      width: { size: TEXT_WIDTH, type: WidthType.DXA }, columnWidths: widths,
      borders: { top: NONE, bottom: NONE, left: NONE, right: NONE, insideHorizontal: NONE, insideVertical: NONE },
      rows: [
        new TableRow({ tableHeader: true, cantSplit: true, children: head.map((text, i) => cell(text, i, { header: true })) }),
        ...rows.map((row, r) => new TableRow({
          cantSplit: true, children: row.map((text, i) => cell(text, i, { last: r === rows.length - 1 })),
        })),
      ],
    }),
  ];
  out.push(new Paragraph({
    children: note ? runs(note, { size: SMALL, italics: true }) : [], spacing: { before: note ? 50 : 0, after: 150 },
  }));
  return out;
}

function pngSize(file) {
  const header = fs.readFileSync(file).subarray(16, 24);
  return { width: header.readUInt32BE(0), height: header.readUInt32BE(4) };
}

function figure({ file, widthIn, caption }) {
  figureCount += 1;
  const full = path.join(REPO, file);
  const { width, height } = pngSize(full);
  const pixels = Math.round(widthIn * 96);
  return [
    new Paragraph({
      children: [new ImageRun({ type: "png", data: fs.readFileSync(full),
                                transformation: { width: pixels, height: Math.round(pixels * height / width) },
                                altText: { title: `Figure ${figureCount}`, description: caption, name: path.basename(file) } })],
      alignment: AlignmentType.CENTER, spacing: { before: 130, after: 50 }, keepNext: true,
    }),
    new Paragraph({
      children: [new TextRun({ text: `Fig. ${figureCount}. `, font: FONT, size: CAPTION, bold: true }), ...runs(caption, { size: CAPTION })],
      alignment: AlignmentType.CENTER, spacing: { after: 160 },
    }),
  ];
}

function render(block) {
  if (block.h1) return [heading(block.h1, 1)];
  if (block.h2) return [heading(block.h2, 2)];
  if (block.p) return [body(block.p)];
  if (block.bullets) return list(block.bullets, false);
  if (block.numbered) return list(block.numbered, true);
  if (block.eq) return [equation(block)];
  if (block.table) return table(block.table);
  if (block.figure) return figure(block.figure);
  throw new Error(`unknown block: ${JSON.stringify(block).slice(0, 80)}`);
}

// ---- document ----------------------------------------------------------------------------------
const front = [
  new Paragraph({ children: [new TextRun({ text: title, font: FONT, size: 34, bold: true })],
                  alignment: AlignmentType.CENTER, spacing: { after: 160 } }),
  ...authorLines.map((line, i) => new Paragraph({
    children: runs(line, { size: i === 0 ? BODY : 20, italics: i > 0 }), alignment: AlignmentType.CENTER,
    spacing: { after: i === authorLines.length - 1 ? 240 : 40 },
  })),
  new Paragraph({
    children: [new TextRun({ text: "Abstract—", font: FONT, size: 20, bold: true, italics: true }), ...runs(abstract, { size: 20, bold: true })],
    alignment: AlignmentType.JUSTIFIED, spacing: { after: 90, line: 240 }, indent: { left: 360, right: 360 },
  }),
  new Paragraph({
    children: [new TextRun({ text: "Keywords—", font: FONT, size: 20, bold: true, italics: true }), ...runs(keywords, { size: 20, italics: true })],
    alignment: AlignmentType.JUSTIFIED, spacing: { after: 160 }, indent: { left: 360, right: 360 },
  }),
];

const referenceList = [
  heading("References", 1),
  ...order.map((key, i) => new Paragraph({
    children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: REFERENCE }), ...runs(references[key], { size: REFERENCE })],
    indent: { left: 500, hanging: 500 }, tabStops: [{ type: TabStopType.LEFT, position: 500 }],
    alignment: AlignmentType.LEFT, spacing: { after: 50, line: 228 }, keepLines: true,
  })),
];

// The statement on AI tools is printed after the references so that the numbered sections end with the conclusion.
const closing = blocks.findIndex((block) => block.unnumbered);
const main = closing < 0 ? blocks : blocks.slice(0, closing);
const after = closing < 0 ? [] : blocks.slice(closing);

const doc = new Document({
  creator: "Project ORBIT", title,
  styles: { default: { document: { run: { font: FONT, size: BODY } } } },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
                                       style: { paragraph: { indent: { left: 500, hanging: 250 } } } }] },
    { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
                                       style: { paragraph: { indent: { left: 500, hanging: 300 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({
      alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 18 })],
    })] }) },
    children: [...front, ...main.flatMap(render), ...referenceList, ...after.flatMap(render)],
  }],
});

const output = path.resolve(process.argv[2] || path.join(__dirname, "research-paper.docx"));
Packer.toBuffer(doc).then(async (packed) => {
  // Drop the archive's folder entries: Word has refused files that carry them when opened through cloud co-editing.
  const archive = await JSZip.loadAsync(packed);
  const clean = new JSZip();
  const parts = Object.values(archive.files).filter((entry) => !entry.dir);
  parts.sort((a, b) => (b.name === "[Content_Types].xml") - (a.name === "[Content_Types].xml"));   // package manifest first
  for (const entry of parts) clean.file(entry.name, await entry.async("nodebuffer"), { createFolders: false });
  fs.writeFileSync(output, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  const words = [abstract, ...main.flatMap(textsOf)].join(" ").replace(/\[@[^\]]+\]/g, "").split(/\s+/).length;
  console.log(`${path.relative(process.cwd(), output)}: ${order.length} references, ${tableCount} tables, ` +
              `${figureCount} figures, about ${words} words before the references`);
});

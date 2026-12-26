// Second half of pptx_build.py: turns its manifest (pictures per slide, script) into the .pptx.
//   node pptx_build.js manifest.json out.pptx
// pptxgenjs places the pictures and the speaker notes; the click steps (a fade-in per picture)
// and the fade between slides are added to the slide XML afterwards, because pptxgenjs has
// no animations.
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const PX_PER_INCH = 144;   // 1920 px across the 13.333 in of a wide slide

// One "fade in on click" effect per picture id, in the form PowerPoint itself writes.
function timing(ids) {
  let id = 3;
  const effects = ids.map((spid) => {
    const [a, b, c, d, e] = [id, id + 1, id + 2, id + 3, id + 4];
    id += 5;
    return `<p:par><p:cTn id="${a}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>` +
      `<p:par><p:cTn id="${b}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>` +
      `<p:par><p:cTn id="${c}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="clickEffect">` +
      `<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>` +
      `<p:set><p:cBhvr><p:cTn id="${d}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>` +
      `<p:tgtEl><p:spTgt spid="${spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>` +
      `</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>` +
      `<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="${e}" dur="350"/>` +
      `<p:tgtEl><p:spTgt spid="${spid}"/></p:tgtEl></p:cBhvr></p:animEffect>` +
      `</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>`;
  });
  return `<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>` +
    `<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>` +
    effects.join("") +
    `</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>` +
    `<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>` +
    `</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>`;
}

async function main() {
  const [manifestPath, out] = process.argv.slice(2);
  const deck = JSON.parse(fs.readFileSync(manifestPath, "utf8"));

  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = deck.title;
  pres.author = deck.author;
  for (const s of deck.slides) {
    const slide = pres.addSlide();
    slide.background = { color: s.background };
    s.images.forEach((image, step) => slide.addImage({
      path: image.file, x: image.x / PX_PER_INCH, y: image.y / PX_PER_INCH,
      w: image.w / PX_PER_INCH, h: image.h / PX_PER_INCH,
      altText: step === 0 ? s.alt : `${s.title}: what click ${step} adds`,
    }));
    slide.addNotes(s.notes);
  }

  const zip = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
  for (let i = 0; i < deck.slides.length; i += 1) {
    const name = `ppt/slides/slide${i + 1}.xml`;
    const xml = await zip.file(name).async("string");
    const ids = [...xml.matchAll(/<p:pic>\s*<p:nvPicPr>\s*<p:cNvPr id="(\d+)"/g)].map((m) => m[1]);
    if (ids.length !== deck.slides[i].images.length) throw new Error(`${name}: ${ids.length} pictures, expected ${deck.slides[i].images.length}`);
    const extra = `<p:transition spd="fast"><p:fade/></p:transition>` + (ids.length > 1 ? timing(ids.slice(1)) : "");
    if (!xml.endsWith("</p:sld>")) throw new Error(`${name}: unexpected end of slide XML`);
    zip.file(name, xml.slice(0, -"</p:sld>".length) + extra + "</p:sld>");
  }
  // write the parts without the ZIP's folder entries (some cloud services refuse files that have them)
  const clean = new JSZip();
  for (const [part, entry] of Object.entries(zip.files)) {
    if (!entry.dir) clean.file(part, await entry.async("nodebuffer"), { createFolders: false });
  }
  fs.writeFileSync(out, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

main().catch((error) => { console.error(error); process.exit(1); });

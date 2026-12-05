// Builds slides/project-orbit-slides.pptx.   cd slides && npm install && node build_slides.js
// Every number on the slides is copied from results/processed/summary.md (the same values as the paper).
const fs = require("fs");
const path = require("path");
const PptxGenJS = require("pptxgenjs");

const REPO = path.resolve(__dirname, "..");
const INK = "191919", MUTED = "666666", RULE = "D9D9D9", PANEL = "F3F3F3";
const CLASSICAL = "257DE0", PQC = "F47230", HYBRID = "00B894", ALERT = "B03A2E";
const FONT = "Arial", W = 13.333, LEFT = 0.6, RIGHT = W - 0.6, TOP = 1.5, BOTTOM = 6.85;

const pptx = new PptxGenJS();
pptx.layout = "LAYOUT_WIDE";
pptx.title = "Project ORBIT";
let count = 0;

function slide(title, notes) {
  const s = pptx.addSlide();
  count += 1;
  s.background = { color: "FFFFFF" };
  s.addText(title, { x: LEFT, y: 0.4, w: RIGHT - LEFT, h: 0.8, fontFace: FONT, fontSize: 28, bold: true, color: INK, valign: "middle", margin: 0 });
  s.addShape(pptx.ShapeType.rect, { x: LEFT, y: 1.22, w: 1.1, h: 0.05, fill: { color: PQC }, line: { color: PQC, width: 0 } });
  s.addText("Project ORBIT", { x: LEFT, y: 7.0, w: 4, h: 0.3, fontFace: FONT, fontSize: 10, color: MUTED, margin: 0 });
  s.addText(String(count), { x: RIGHT - 1, y: 7.0, w: 1, h: 0.3, fontFace: FONT, fontSize: 10, color: MUTED, align: "right", margin: 0 });
  if (notes) s.addNotes(notes);
  return s;
}

function bullets(s, items, box, size = 18) {
  const runs = items.map((item, i) => ({ text: item, options: { bullet: { indent: 18 }, breakLine: i < items.length - 1 } }));
  s.addText(runs, { ...box, fontFace: FONT, fontSize: size, color: INK, valign: "top", paraSpaceAfter: 9, margin: 0 });
}

function picture(s, file, box) {            // fit the image inside the box, keeping its proportions
  const head = fs.readFileSync(path.join(REPO, file)).subarray(16, 24);
  const ratio = head.readUInt32BE(0) / head.readUInt32BE(4);
  const w = Math.min(box.w, box.h * ratio), h = w / ratio;
  s.addImage({ path: path.join(REPO, file), x: box.x + (box.w - w) / 2, y: box.y + (box.h - h) / 2, w, h });
}

function takeaways(s, items, x = 9.0, w = RIGHT - 9.0) {      // big number + one line, stacked
  const step = Math.min(1.5, (BOTTOM - TOP) / items.length);
  items.forEach(([big, text, color], i) => {
    const y = TOP + i * step;
    s.addShape(pptx.ShapeType.rect, { x, y: y + 0.05, w: 0.07, h: step - 0.3, fill: { color: color || INK }, line: { color: color || INK, width: 0 } });
    s.addText(big, { x: x + 0.25, y, w: w - 0.25, h: 0.55, fontFace: FONT, fontSize: 26, bold: true, color: INK, margin: 0, valign: "middle" });
    s.addText(text, { x: x + 0.25, y: y + 0.55, w: w - 0.25, h: step - 0.75, fontFace: FONT, fontSize: 14, color: MUTED, margin: 0, valign: "top" });
  });
}

function table(s, head, rows, colW, y = TOP, size = 14, mark = {}) {
  const cell = (text, opts) => ({ text, options: { fontFace: FONT, fontSize: size, color: INK, valign: "middle", margin: [4, 8, 4, 8], ...opts } });
  const body = rows.map((row, r) => row.map((text) => cell(text, mark[r] ? { fill: { color: mark[r] }, bold: true } : {})));
  s.addTable([head.map((text) => cell(text, { bold: true, fill: { color: PANEL } })), ...body],
             { x: LEFT, y, w: colW.reduce((a, b) => a + b, 0), colW, border: { type: "solid", pt: 0.75, color: RULE } });
}

function panel(s, heading, text, box, color = INK) {
  s.addShape(pptx.ShapeType.rect, { ...box, fill: { color: PANEL }, line: { color: PANEL, width: 0 } });
  s.addShape(pptx.ShapeType.rect, { x: box.x, y: box.y, w: 0.07, h: box.h, fill: { color }, line: { color, width: 0 } });
  s.addText([{ text: heading, options: { bold: true, fontSize: 16, color: INK, breakLine: true } }, { text, options: { fontSize: 14, color: INK } }],
            { x: box.x + 0.25, y: box.y + 0.1, w: box.w - 0.4, h: box.h - 0.2, fontFace: FONT, valign: "top", margin: 0, paraSpaceAfter: 4 });
}

// ---------------------------------------------------------------- 1 title
{
  const s = pptx.addSlide();
  count += 1;
  s.background = { color: "FFFFFF" };
  s.addShape(pptx.ShapeType.rect, { x: LEFT, y: 2.0, w: 1.4, h: 0.07, fill: { color: PQC }, line: { color: PQC, width: 0 } });
  s.addText("Post-Quantum and Hybrid TLS 1.3 for Scientific Data Acquisition",
            { x: LEFT, y: 2.25, w: 11.5, h: 1.7, fontFace: FONT, fontSize: 40, bold: true, color: INK, margin: 0, valign: "top" });
  s.addText("Cost, scalability and attack resistance of a mutually authenticated link",
            { x: LEFT, y: 4.05, w: 11.5, h: 0.6, fontFace: FONT, fontSize: 22, color: MUTED, margin: 0 });
  s.addText([{ text: "[Student name]", options: { highlight: "FFFF00" } }, { text: "   ·   " }, { text: "[Section]", options: { highlight: "FFFF00" } }],
            { x: LEFT, y: 5.3, w: 11.5, h: 0.45, fontFace: FONT, fontSize: 18, color: INK, margin: 0 });
  s.addText("Advanced Cryptographic Systems · Major Research Project, Track D · 19 December 2026",
            { x: LEFT, y: 5.8, w: 11.5, h: 0.4, fontFace: FONT, fontSize: 14, color: MUTED, margin: 0 });
  s.addNotes("One sentence: I measured what it costs to protect an instrument-to-server link with the new NIST post-quantum standards, and where that cost is paid.");
}

// ---------------------------------------------------------------- 2 motivation
{
  const s = slide("Why this matters", "Record-now-decrypt-later makes this a problem today, not when the quantum computer arrives. About 1 minute.");
  bullets(s, [
    "Shor's algorithm breaks X25519 and ECDSA once a large quantum computer exists",
    "Record now, decrypt later: instrument data can stay valuable for years",
    "NIST standards since August 2024: ML-KEM (FIPS 203) and ML-DSA (FIPS 204), shipped in OpenSSL 3.5",
    "An instrument link is machine to machine: both ends must authenticate, records are small and frequent, many devices reconnect at once",
  ], { x: LEFT, y: TOP, w: 6.6, h: 5.2 });
  const x = 7.7, w = RIGHT - 7.7;
  panel(s, "1. Size", "ML-DSA-65 signature 3,309 bytes and public key 1,952 bytes, against about 72 and 65 for ECDSA P-256. Mutual authentication pays twice.", { x, y: TOP, w, h: 1.55 }, PQC);
  panel(s, "2. Unknown cost for this traffic", "Published measurements are mostly web traffic with server-only authentication.", { x, y: TOP + 1.75, w, h: 1.3 }, CLASSICAL);
  panel(s, "3. Threats TLS does not cover", "An old valid measurement replayed in a new session; a device labelling data with another device's name.", { x, y: TOP + 3.25, w, h: 1.55 }, ALERT);
}

// ---------------------------------------------------------------- 3 questions
{
  const s = slide("Research questions and contribution", "State clearly: no new cryptography. The novelty is the application and the solved problem.");
  bullets(s, [
    "RQ1  How do classical, hybrid and post-quantum compare in session establishment?",
    "RQ2  Does the configuration affect the transfer of measurements?",
    "RQ3  How do link delay, loss, session length and the number of devices change the trade-off?",
    "RQ4  Which attacks does the design stop, and what remains open?",
  ], { x: LEFT, y: TOP, w: 6.6, h: 5.2 });
  const x = 7.7, w = RIGHT - 7.7;
  panel(s, "Novel application", "Standard post-quantum cryptography deployed and evaluated for instrument data acquisition with mutual authentication.", { x, y: TOP, w, h: 1.5 }, HYBRID);
  panel(s, "Problem solving", "The extra round trips of post-quantum mutual TLS are traced to their cause at packet level and removed.", { x, y: TOP + 1.7, w, h: 1.5 }, PQC);
  panel(s, "Not a new algorithm", "Only standard algorithms from OpenSSL 3.5. Nothing cryptographic is implemented by hand.", { x, y: TOP + 3.4, w, h: 1.3 }, INK);
}

// ---------------------------------------------------------------- 4 related work
{
  const s = slide("Related work and the gap", "The effects are known from web settings. My work is a controlled confirmation for this workload. Doynov et al. is the closest.");
  table(s, ["Study", "Setting", "Mutual auth.", "Limit for this question"], [
    ["Paquin et al., 2020", "TLS 1.3, web; emulated delay and loss", "No", "Pre-standard algorithms"],
    ["Sikeridis et al., 2020", "TLS 1.3, web; Internet paths", "No", "Signatures only; pre-standard"],
    ["Kampanakis and Childs-Klein, 2024", "TLS 1.3, web and cloud", "No", "ML-DSA simulated by enlarged RSA chains"],
    ["Doynov et al., 2026", "Mutual TLS 1.3 gateway, OpenSSL 3.6", "Yes", "Operational focus; local link only"],
    ["This work", "Mutual TLS 1.3; instrument records", "Yes", "One machine; emulated link"],
  ], [3.4, 4.0, 1.5, 3.2], TOP, 14, { 4: "E6F8F4" });
  s.addText("Gap: no single study combines the three configurations, mutual authentication on the final standards, set-up and data transfer measured separately, a packet-level explanation with a measured remedy, and attacks on the same system.",
            { x: LEFT, y: 5.35, w: RIGHT - LEFT, h: 1.2, fontFace: FONT, fontSize: 16, color: INK, margin: 0, valign: "top" });
}

// ---------------------------------------------------------------- 5 architecture
{
  const s = slide("Proposed solution: the ORBIT acquisition channel", "Walk left to right. Point at the four server checks: 1 and 2 are TLS, 3 and 4 are mine, above TLS.");
  picture(s, "paper/figures/architecture.png", { x: LEFT, y: TOP - 0.1, w: RIGHT - LEFT, h: 4.75 });
  s.addText("TLS 1.3 only, one cipher suite, one key-exchange group: nothing to downgrade.  Above TLS: identity binding and a replay check that survives across sessions.",
            { x: LEFT, y: 6.25, w: RIGHT - LEFT, h: 0.6, fontFace: FONT, fontSize: 15, color: MUTED, margin: 0 });
}

// ---------------------------------------------------------------- 6 configurations
{
  const s = slide("Three configurations, one staged migration", "They differ only in the key-exchange group and the certificate algorithm, so differences in the results come from those two choices.");
  table(s, ["Configuration", "Key establishment", "Authentication (both directions)", "Role"], [
    ["Classical", "X25519", "ECDSA P-256 certificates", "Existing: today's practice"],
    ["Post-quantum", "ML-KEM-768", "ML-DSA-65 certificates", "Existing: full replacement"],
    ["Hybrid", "X25519MLKEM768", "ECDSA P-256 certificates", "Proposed first stage"],
  ], [2.4, 2.9, 3.9, 2.93], TOP, 15, { 2: "E6F8F4" });
  s.addText("Record protection is AES-256-GCM in all three.", { x: LEFT, y: 3.75, w: 8, h: 0.4, fontFace: FONT, fontSize: 14, color: MUTED, margin: 0 });
  const w = (RIGHT - LEFT - 0.4) / 2;
  panel(s, "Stage 1: hybrid key establishment, now", "Recorded traffic stays secret as long as either X25519 or ML-KEM holds. This is the protection that cannot be added later.", { x: LEFT, y: 4.45, w, h: 1.7 }, HYBRID);
  panel(s, "Stage 2: post-quantum authentication", "ML-DSA certificates, together with long-lived sessions and a larger TCP initial window. The measurements show why both are needed.", { x: LEFT + w + 0.4, y: 4.45, w, h: 1.7 }, PQC);
}

// ---------------------------------------------------------------- 7 method
{
  const s = slide("Method: a reproducible testbed", "Everything runs with one command in Docker. The packet size limit matters: without it a 16 kB flight is one loopback packet and the effect disappears.");
  bullets(s, [
    "Python 3.15 on OpenSSL 3.5.9, one Docker container, 199 automated tests",
    "Link emulated with Linux netem, 1,500-byte packets: local, 50 ms, 50 ms + 1% loss, 50 ms + initial window 30",
  ], { x: LEFT, y: TOP, w: 5.9, h: 2.3 }, 16);
  bullets(s, [
    "Set-up and data transfer measured by separate experiments; medians with 25th to 75th percentile; failures counted",
    "Cost model:  T_setup ≈ (3 + x_s + x_d) · RTT + T_compute,  x = 1 if a flight needs more than 10 packets",
  ], { x: 6.9, y: TOP, w: RIGHT - 6.9, h: 2.3 }, 16);
  picture(s, "paper/figures/server_checks.png", { x: LEFT, y: 3.75, w: RIGHT - LEFT, h: 3.1 });
}

// ---------------------------------------------------------------- 8 handshake cost
{
  const s = slide("Result 1: a handshake 12.7 times larger", "Almost all the growth is authentication, not key exchange. That is why hybrid is cheap.");
  picture(s, "results/figures/fig1_handshake_cost.png", { x: LEFT, y: TOP, w: 8.1, h: 5.2 });
  takeaways(s, [
    ["31,681 bytes", "post-quantum handshake, against 2,492 classical", PQC],
    ["4,756 bytes", "hybrid: 1.9 times classical", HYBRID],
    ["about 3×", "processor time per handshake (device 0.67 → 2.04 ms)", PQC],
    ["14.4 kB", "of each direction is two ML-DSA certificates and one signature", INK],
  ]);
}

// ---------------------------------------------------------------- 9 set-up
{
  const s = slide("Result 2: two extra round trips on a 50 ms link", "Three round trips become five. The fourth panel shows the fix.");
  picture(s, "results/figures/fig2_session_setup.png", { x: LEFT, y: TOP, w: 8.1, h: 5.2 });
  takeaways(s, [
    ["157 ms", "classical: three round trips", CLASSICAL],
    ["158 ms", "hybrid: at most 0.6 ms more", HYBRID],
    ["257 ms", "post-quantum: five round trips", PQC],
    ["161 ms", "post-quantum with the initial window raised to 30", PQC],
  ]);
}

// ---------------------------------------------------------------- 10 why
{
  const s = slide("Why: flights larger than TCP's initial window", "This is the capture, not a sketch. Ten packets leave, the rest wait one round trip for an acknowledgement. Mutual authentication means it happens in both directions.");
  picture(s, "paper/figures/handshake_timeline.png", { x: LEFT, y: TOP - 0.1, w: 8.3, h: 5.5 });
  takeaways(s, [
    ["12 packets", "server flight, 15,899 bytes: ten leave, two wait", PQC],
    ["11 packets", "device flight, 14,389 bytes: ten leave, one waits", PQC],
    ["x_s = x_d = 1", "matches the cost model: 3 + 1 + 1 = 5 round trips", INK],
    ["Window 30", "each flight leaves in one burst", HYBRID],
  ], 9.2, RIGHT - 9.2);
}

// ---------------------------------------------------------------- 11 data transfer
{
  const s = slide("Result 3: after set-up there is no difference", "All three use the same AES-256-GCM, so this is expected. The table shows the set-up penalty shrinking with session length.");
  takeaways(s, [
    ["51.2 ms in all three", "latency of a 4 kB measurement on the 50 ms link (51.21 classical, 51.18 post-quantum, 51.15 hybrid)", INK],
    ["6.8 µs", "AES-256-GCM encryption of 4 kB, identical in all three", INK],
    ["no penalty", "in bulk throughput; with 1% loss, loss decides, not cryptography", INK],
  ], LEFT, 5.4);
  s.addText("Extra total time of a session of N measurements, 50 ms link", { x: 6.6, y: TOP, w: RIGHT - 6.6, h: 0.4, fontFace: FONT, fontSize: 15, bold: true, color: INK, margin: 0 });
  const cell = (text, opts = {}) => ({ text, options: { fontFace: FONT, fontSize: 14, color: INK, align: "center", valign: "middle", ...opts } });
  s.addTable([
    ["", "N = 1", "N = 10", "N = 100", "N = 1000"].map((t) => cell(t, { bold: true, fill: { color: PANEL } })),
    [cell("Post-quantum", { align: "left", bold: true }), cell("+48.1%"), cell("+15.0%"), cell("+1.9%"), cell("+0.2%")],
    [cell("Hybrid", { align: "left", bold: true }), cell("+0.2%"), cell("+0.1%"), cell("+0.0%"), cell("+0.0%")],
  ], { x: 6.6, y: TOP + 0.5, w: RIGHT - 6.6, colW: [1.73, 1.1, 1.1, 1.1, 1.1], border: { type: "solid", pt: 0.75, color: RULE } });
  panel(s, "Design rule", "Keep the session open. An instrument that reconnects for every reading pays +48% each time; one that sends 100 readings per session pays under 2%.", { x: 6.6, y: 4.3, w: RIGHT - 6.6, h: 1.6 }, HYBRID);
}

// ---------------------------------------------------------------- 12 scalability
{
  const s = slide("Scalability: 100 devices connecting at once", "As after a power cut. Relative figures only: both ends ran on one laptop.");
  picture(s, "results/figures/fig6_concurrent_setup.png", { x: LEFT, y: TOP, w: 8.1, h: 5.2 });
  takeaways(s, [
    ["117 vs 69 ms", "local link, post-quantum vs classical (hybrid 71 ms)", PQC],
    ["322 vs 205 ms", "50 ms link: still about two extra round trips (hybrid 207 ms)", PQC],
    ["0 failed", "connections in the whole experiment", HYBRID],
    ["200 vs 70 kB", "memory per open session, both ends (hybrid 89 kB)", PQC],
  ]);
}

// ---------------------------------------------------------------- 13 security
{
  const s = slide("Security: seven attacks against the live system", "Same outcome in all three configurations, 21 runs. Row 4 is the control: it proves TLS alone does not stop cross-session replay.");
  table(s, ["#", "Attack", "Defence", "Outcome"], [
    ["1", "Measurement modified in transit", "AES-256-GCM tag", "Blocked"],
    ["2", "Encrypted record delivered twice", "Record number in the nonce", "Blocked"],
    ["3", "Old measurement sent again in a new session", "Server sequence check", "Blocked"],
    ["4", "Same as 3, server check switched off (control)", "None", "Succeeded: stored twice"],
    ["5", "Device certificate from an untrusted authority", "Server validates certificate", "Blocked"],
    ["6", "Fake acquisition server", "Device validates certificate", "Blocked"],
    ["7", "Device labels data with another device's name", "Identity binding", "Blocked"],
  ], [0.5, 5.3, 3.5, 2.83], TOP, 14, { 3: "FDECEA" });
  s.addText("Functional tests, not proofs. Quantum resistance is a property of the algorithms: hybrid protects recorded traffic now; its authentication stays classical until stage 2.",
            { x: LEFT, y: 5.85, w: RIGHT - LEFT, h: 0.9, fontFace: FONT, fontSize: 15, color: MUTED, margin: 0, valign: "top" });
}

// ---------------------------------------------------------------- 14 demo
{
  const s = slide("Live demo", "Switch to the terminal. Follow slides/demo-script.md. If Docker fails, show the recorded output in the script.");
  bullets(s, [
    "./run.sh demo classical   then   ./run.sh demo pqc   then   ./run.sh demo hybrid",
    "1. Secure session: the negotiated key exchange and the signature algorithm of each side",
    "2. Five measurements from detector-01, each accepted by the server",
    "3. Seven attacks against the live server: six blocked, the control succeeds",
    "./run.sh test: 199 automated tests",
  ], { x: LEFT, y: TOP, w: 7.4, h: 5.2 }, 17);
  panel(s, "What to look for", "Classical: X25519 and ECDSA.  Post-quantum: MLKEM768 and mldsa65.  Hybrid: X25519MLKEM768 with ECDSA.  The attack results are the same in all three.", { x: 8.4, y: TOP, w: RIGHT - 8.4, h: 2.4 }, CLASSICAL);
}

// ---------------------------------------------------------------- 15 limits
{
  const s = slide("Weaknesses and limits", "Say these before being asked. The loss result is honestly inconclusive.");
  const w = (RIGHT - LEFT - 0.4) / 2;
  bullets(s, [
    "Hybrid stage: authentication is still classical. A future quantum attacker on the path could impersonate a device or the server",
    "Replay check needs durable state on device and server",
    "Larger handshakes as a denial-of-service surface: not evaluated",
    "Keys in files, no certificate revocation",
  ], { x: LEFT, y: TOP, w, h: 5.2 }, 17);
  bullets(s, [
    "One laptop, emulated link, software endpoints, synthetic records",
    "Byte and round-trip counts carry over to other hardware; absolute times do not",
    "1% loss: 8%, 10% and 4% of set-ups were slow, with ±4 points of uncertainty. Not enough to say whether the larger handshake suffers more",
    "Effects known from web studies: this is a confirmation, not a discovery",
  ], { x: LEFT + w + 0.4, y: TOP, w, h: 5.2 }, 17);
}

// ---------------------------------------------------------------- 16 conclusion
{
  const s = slide("Conclusion", "End on the recommendation. Then questions.");
  const w = (RIGHT - LEFT - 0.4) / 2;
  panel(s, "Adopt hybrid key establishment now", "2,264 extra handshake bytes and at most 0.6 ms. Recorded traffic is protected from today.", { x: LEFT, y: TOP, w, h: 1.5 }, HYBRID);
  panel(s, "Prepare post-quantum authentication with transport tuning", "Long-lived sessions and an initial window of 30 bring 257 ms back to 161 ms.", { x: LEFT + w + 0.4, y: TOP, w, h: 1.5 }, PQC);
  bullets(s, [
    "The cost is in session set-up and is mostly a matter of size, not computation",
    "After set-up the three configurations are indistinguishable",
    "TLS does not stop replay across sessions; an application-level sequence check does",
    "Future work: real instrument hardware and network, loss above 1%, more than 100 devices, shorter chains and resumption, revocation, hybrid signatures",
  ], { x: LEFT, y: 3.3, w: RIGHT - LEFT, h: 2.6 }, 17);
  s.addText([{ text: "Individual contribution and use of AI tools: " }, { text: "[to be completed, see paper/contribution-statement.md]", options: { highlight: "FFFF00" } }],
            { x: LEFT, y: 6.2, w: RIGHT - LEFT, h: 0.5, fontFace: FONT, fontSize: 14, color: INK, margin: 0 });
}

pptx.writeFile({ fileName: path.join(__dirname, "project-orbit-slides.pptx") }).then((file) => console.log(`${path.basename(file)}: ${count} slides`));

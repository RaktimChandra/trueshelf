// TrueShelf: VoyageHack 4.0 Round 2 (prototype submission) deck, 10 slides.
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.APPLY_THEME);
const { imageSize } = require("./size.js");

const THEME = {
  name: "TrueShelf",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: { dk1: "13202A", lt1: "FFFFFF", dk2: "3B4954", lt2: "F5F2EC", accent1: "D9481C", accent2: "0F7A63", accent3: "1D4E89",
    accent4: "A86A10", accent5: "6B7680", accent6: "B3261E", hlink: "1D4E89", folHlink: "6B7680" },
};
const HEX = { ink: "13202A", ink2: "3B4954", ink3: "6B7680", paper: "F5F2EC", line: "E2DCCF", accent: "D9481C", accentSoft: "FBE6DC",
  good: "0F7A63", goodSoft: "DCF0E9", warnSoft: "F8ECD2", blue: "1D4E89", blueSoft: "E1EBF6", white: "FFFFFF", bad: "B3261E", badSoft: "F7DEDB" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.author = "Team vortexxx";
pres.title = "TrueShelf: VoyageHack 4.0 prototype submission";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "DARK", background: { color: C.text1 }, objects: [] });
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { text: { text: "TrueShelf · team vortexxx · VoyageHack 4.0 · Multi-Supplier Optimization · prototype round", options: { x: 0.5, y: 7.1, w: 9, h: 0.26, fontSize: 9, color: C.accent5, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 12.3, h: 0.62, fontFace: "Cambria", fontSize: 28, bold: true, color: C.text1, margin: 0, valign: "top" }, text: "" } },
  ],
  slideNumber: { x: 12.4, y: 7.1, w: 0.45, h: 0.26, fontSize: 9, color: C.accent5, align: "right" },
});

const T = (slide, text, o) => slide.addText(text, { isTextBox: true, margin: 0, fontFace: "Calibri", color: C.text1, valign: "top", ...o });
const card = (slide, x, y, w, h, fill, name, line = HEX.line) => slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: line, width: 0.75 }, objectName: name });
const label = (slide, text, x, y, w, col = C.accent1) => T(slide, text.toUpperCase(), { x, y, w, h: 0.26, fontSize: 10.5, bold: true, color: col, charSpacing: 2 });
const shot = (slide, file, x, y, w, name, maxH) => {
  const [pw, ph] = imageSize("shots/" + file);
  let h = w * ph / pw, ww = w;
  if (maxH && h > maxH) { h = maxH; ww = h * pw / ph; }
  slide.addImage({ path: "shots/" + file, x, y, w: ww, h, objectName: name, altText: name,
    shadow: { type: "outer", color: "13202A", blur: 6, offset: 2, angle: 90, opacity: 0.18 } });
  return { w: ww, h };
};
const sub = (slide, text) => T(slide, text, { x: 0.5, y: 0.93, w: 12.3, h: 0.34, fontSize: 13.5, color: C.text2 });
const stat = (slide, big, small, x, y, w, col = C.accent2, bigSize = 28) => {
  T(slide, big, { x, y, w, h: 0.5, fontFace: "Cambria", fontSize: bigSize, bold: true, color: col });
  T(slide, small, { x, y: y + 0.52, w, h: 0.62, fontSize: 11.5, color: C.text2 });
};
const bullets = (slide, items, x, y, w, h, size = 12) => T(slide, items.map((t, i) => {
  if (Array.isArray(t)) return { text: t[0], options: { bullet: { indent: 12 }, breakLine: i < items.length - 1, ...t[1] } };
  return { text: t, options: { bullet: { indent: 12 }, breakLine: i < items.length - 1 } };
}), { x, y, w, h, fontSize: size, color: C.text2, paraSpaceAfter: 5 });
const runs = (slide, parts, o) => T(slide, parts.map(([t, opt], i) => ({ text: t, options: { ...(opt || {}), breakLine: false } })), o);

// ======================================================= 1. COVER
pres.addSection({ title: "Cover" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Cover" });
  s.addImage({ path: "logo.png", x: 0.6, y: 0.6, w: 0.62, h: 0.525, objectName: "logo" });
  T(s, "TBO VOYAGEHACK 4.0  ·  ROUND 2  ·  PROTOTYPE", { x: 1.38, y: 0.7, w: 5.6, h: 0.32, fontSize: 11, bold: true, color: "A9B3BA", charSpacing: 2 });
  T(s, "TrueShelf", { x: 0.6, y: 1.45, w: 6.2, h: 1.05, fontFace: "Cambria", fontSize: 60, bold: true, color: C.background1 });
  T(s, "Every supplier's version of the same hotel, room or experience: on one shelf, at its true price.",
    { x: 0.6, y: 2.6, w: 5.7, h: 1.0, fontSize: 20, color: "E6E1D6" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 3.78, w: 4.55, h: 0.44, rectRadius: 0.22, fill: { color: "24394A" }, line: { color: "2E4252", width: 0.75 }, objectName: "track pill" });
  T(s, "Track: Multi-Supplier Optimization (Hotels + Sightseeing)", { x: 0.78, y: 3.86, w: 4.3, h: 0.3, fontSize: 12.5, color: C.background1 });
  T(s, "All eight requirements in the brief are built, measured on held-out data and runnable in your browser.",
    { x: 0.6, y: 4.42, w: 5.6, h: 0.6, fontSize: 13, italic: true, color: "E8633A" });
  s.addImage({ path: "qr.png", x: 0.6, y: 5.3, w: 1.25, h: 1.25, objectName: "QR code to the proof page", altText: "QR code: raktimchandra.github.io/trueshelf" });
  T(s, [
    { text: "Team vortexxx", options: { bold: true, color: C.background1, breakLine: true } },
    { text: "Raktim Chandra (lead) · Nipun Dewangan · Pronov Mazumdar", options: { color: "C9D1D6", breakLine: true } },
    { text: "SRM Institute of Science and Technology, Chennai", options: { color: "A9B3BA", breakLine: true } },
    { text: "Scan: live prototype · video · code · 64 tests", options: { color: "A9B3BA", italic: true } },
  ], { x: 2.05, y: 5.32, w: 4.6, h: 1.25, fontSize: 12.5, paraSpaceAfter: 2 });
  s.addImage({ path: "shots/list_c.png", x: 6.85, y: 0.6, w: 6.0, h: 3.75, objectName: "prototype screenshot", altText: "TrueShelf hotel shelf for Dubai",
    shadow: { type: "outer", color: "000000", blur: 14, offset: 4, angle: 90, opacity: 0.45 } });
  const [pw, ph] = imageSize("shots/phone_c.png");
  s.addImage({ path: "shots/phone_c.png", x: 11.05, y: 3.05, w: 1.75, h: 1.75 * ph / pw, objectName: "phone screenshot", altText: "Content & photos view on a phone",
    shadow: { type: "outer", color: "000000", blur: 12, offset: 4, angle: 90, opacity: 0.5 } });
  T(s, "Hotel shelf (desktop) and the new Content & photos view (phone)", { x: 6.85, y: 4.5, w: 4.0, h: 0.5, fontSize: 11, color: "A9B3BA" });
  T(s, [{ text: "Proof page  raktimchandra.github.io/trueshelf", options: { breakLine: true } }, { text: "Code        github.com/RaktimChandra/trueshelf" }],
    { x: 6.85, y: 6.2, w: 6.0, h: 0.6, fontSize: 11, color: "C9D1D6", fontFace: "Consolas" });
}

// ======================================================= 2. PROBLEM
pres.addSection({ title: "Problem" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem" });
  s.addText("One hotel, five versions, and an agent left to guess", { placeholder: "title" });
  sub(s, "TBO buys the same hotel, room and ticket from many suppliers. Each names, prices, describes and photographs it differently.");
  label(s, "What an agent sees today (measured in our supplier world)", 0.5, 1.5, 7.2);
  const items = [
    ["2.9×", "supplier records per real hotel: 1,657 records describe 574 hotels, so the same property fills several cards."],
    ["25–65%", "of rooms sold by two or more suppliers: the cheapest headline is not the best deal once meals, cancellation and supplier risk count (avg gap ₹1,129–1,373)."],
    ["18.8", "images per hotel when every feed is shown, 9.3 of them duplicate copies, 4.1 watermarked, some “no image” tiles."],
    ["2.7 / 5", "attractions on a city's first sightseeing screen sorted by price; the same product appears up to 4 times."],
  ];
  items.forEach(([b, t], i) => {
    const y = 1.88 + i * 1.18;
    card(s, 0.5, y, 7.2, 1.04, HEX.white, "problem card " + (i + 1));
    T(s, b, { x: 0.7, y: y + 0.2, w: 1.7, h: 0.6, fontFace: "Cambria", fontSize: 28, bold: true, color: C.accent1 });
    T(s, t, { x: 2.45, y: y + 0.16, w: 5.1, h: 0.78, fontSize: 13, color: C.text2, valign: "middle" });
  });
  card(s, 8.05, 1.5, 4.78, 5.36, HEX.paper, "why it matters");
  label(s, "Why it matters to TBO", 8.3, 1.72, 4.3);
  T(s, "87%", { x: 8.3, y: 2.08, w: 4.3, h: 0.6, fontFace: "Cambria", fontSize: 34, bold: true, color: C.accent2 });
  T(s, "of TBO's gross profit comes from hotels and ancillaries (Q2 FY26 investor presentation). Listing quality is a profit lever, not a cosmetic one.",
    { x: 8.3, y: 2.72, w: 4.3, h: 0.95, fontSize: 12.5, color: C.text2 });
  bullets(s, [
    "Duplicate cards hide the real choice and slow the agent down.",
    "A headline price that is not like-for-like gets booked, then cancelled or disputed.",
    "Unreliable suppliers at the top mean failed confirmations and re-accommodation cost.",
    "Missing or wrong content (a pool that does not exist) becomes a complaint after travel.",
  ], 8.3, 3.8, 4.35, 2.4, 12.5);
  T(s, "Real supplier feeds are not available to teams, so we built a synthetic world with known truth that reproduces these failure modes; every number in this deck is measured against that truth.",
    { x: 8.3, y: 6.15, w: 4.35, h: 0.66, fontSize: 10, italic: true, color: C.accent5 });
}

// ======================================================= 3. SOLUTION
pres.addSection({ title: "Solution" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Solution" });
  s.addText("One pipeline from supplier feeds to a shelf agents can trust", { placeholder: "title" });
  sub(s, "Four layers, each measured on its own. Rules where rules work; small, calibrated models where they do not; no chatbot.");
  // feed box
  card(s, 0.5, 1.75, 1.85, 3.5, HEX.paper, "supplier feeds");
  T(s, "Supplier feeds", { x: 0.65, y: 1.9, w: 1.6, h: 0.3, fontSize: 13, bold: true });
  bullets(s, ["Hotels", "Room names", "Rates & terms", "Amenities, photos, descriptions", "Sightseeing products", "Booking outcomes"], 0.65, 2.3, 1.62, 2.9, 11.5);
  const layers = [
    ["1", "Identity", "Same place? Same room? Same experience?", "Hotels: 23 signals, calibrated model, one-supplier-one-building rule. Rooms: grammar that never merges what it cannot read. Sightseeing: attraction + experience atoms."],
    ["2", "Golden content", "Best of every supplier", "Amenities by truth discovery; photos fingerprinted, de-duplicated, best copy chosen, wrong-hotel photos flagged; description scored and cleaned."],
    ["3", "Like-for-like price", "What it really costs", "Price minus meals and inclusions, plus cancellation exposure, minus pay-later benefit, plus expected supplier-failure cost, in rupees."],
    ["4", "ShelfRank", "What to show first", "Value, quality, TBO margin × success chance, supplier trust; diversity so the first screen is not one product repeated; Platinum lift capped."],
  ];
  layers.forEach(([n, h, q, d], i) => {
    const x = 2.65 + i * 2.55;
    card(s, x, 1.75, 2.35, 3.5, i === 3 ? HEX.accentSoft : HEX.white, "layer " + n);
    s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 1.9, w: 0.42, h: 0.42, fill: { color: i === 3 ? HEX.accent : HEX.ink }, line: { color: i === 3 ? HEX.accent : HEX.ink }, objectName: "layer badge " + n });
    T(s, n, { x: x + 0.15, y: 1.97, w: 0.42, h: 0.3, fontSize: 13, bold: true, color: C.background1, align: "center" });
    T(s, h, { x: x + 0.65, y: 1.92, w: 1.65, h: 0.4, fontSize: 14.5, bold: true, fontFace: "Cambria" });
    T(s, q, { x: x + 0.15, y: 2.45, w: 2.1, h: 0.5, fontSize: 12, italic: true, color: C.accent1 });
    T(s, d, { x: x + 0.15, y: 2.95, w: 2.1, h: 1.45, fontSize: 11.5, color: C.text2 });
    const res = ["Held-out F1 0.996 for hotels, rooms and experiences", "Photo de-dup F1 0.993 · completeness 74% → 91%", "Cheapest headline ≠ best deal in 25–65% of rooms", "First-screen failures 4.08 → 2.42 per 100"][i];
    s.addShape(pres.shapes.RECTANGLE, { x: x + 0.12, y: 4.42, w: 2.11, h: 0.7, fill: { color: i === 3 ? "F6D3C3" : HEX.paper }, line: { color: i === 3 ? "F6D3C3" : HEX.paper }, objectName: "layer result " + n });
    T(s, res, { x: x + 0.2, y: 4.47, w: 1.95, h: 0.62, fontSize: 11, bold: true, color: i === 3 ? C.accent1 : C.accent2, valign: "middle" });
    if (i < 3) s.addShape(pres.shapes.CHEVRON, { x: x + 2.38, y: 3.35, w: 0.14, h: 0.3, fill: { color: HEX.ink3 }, line: { color: HEX.ink3 }, objectName: "arrow " + n });
  });
  s.addShape(pres.shapes.CHEVRON, { x: 2.43, y: 3.35, w: 0.14, h: 0.3, fill: { color: HEX.ink3 }, line: { color: HEX.ink3 }, objectName: "arrow feeds" });
  // loops
  card(s, 0.5, 5.48, 6.05, 1.42, HEX.blueSoft, "review desk");
  T(s, "Mapping Review Desk", { x: 0.7, y: 5.6, w: 5.7, h: 0.3, fontSize: 13.5, bold: true, color: C.accent3 });
  T(s, "Only pairs the model is unsure about reach a person: 39 of 102,100 candidate hotel pairs (0.04%), ordered by booking value at risk, each with the reasons. Decisions become training labels.",
    { x: 0.7, y: 5.95, w: 5.7, h: 0.9, fontSize: 11.5, color: C.text2 });
  card(s, 6.78, 5.48, 6.05, 1.42, HEX.goodSoft, "reliability ledger");
  T(s, "Supplier Reliability Ledger", { x: 6.98, y: 5.6, w: 5.7, h: 0.3, fontSize: 13.5, bold: true, color: C.accent2 });
  T(s, "From TBO's own booking outcomes: price jumps, confirmation failures and supplier cancellations per supplier × destination, with 90% intervals; thin evidence is pulled towards the city average.",
    { x: 6.98, y: 5.95, w: 5.7, h: 0.9, fontSize: 11.5, color: C.text2 });
}

// ======================================================= 4. HOTELS: IDENTITY & ROOMS
pres.addSection({ title: "Hotels" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Hotels" });
  s.addText("Hotels: one card per real property, rooms mapped like-for-like", { placeholder: "title" });
  sub(s, "Held-out: the model scoring each city was trained only on the other two cities, so these numbers are what a new destination would see.");
  stat(s, "0.996 vs 0.795", "Hotel matching F1 with no human, vs a name-similarity + distance rule. Precision 99.85%: wrong merges are the costly error.", 0.5, 1.45, 4.2, C.accent2, 26);
  stat(s, "39 of 102,100", "candidate pairs go to a person (0.04%); everything else merges or stays apart automatically.", 0.5, 2.6, 4.2, C.accent3, 26);
  stat(s, "0.996 vs 0.21", "Room mapping F1 vs fuzzy room-name matching. Rate-plan words (“Breakfast Included”, “NRF”) stripped from names.", 0.5, 3.75, 4.2, C.accent2, 26);
  label(s, "How", 0.5, 4.95, 4.2);
  bullets(s, [
    "Clean: transliteration (Qasr/Kasr), abbreviations (HTL, STES), typo repair, swapped lat/lon fixed.",
    "Block by map cell + rare name words; score 23 signals; calibrated gradient boosting.",
    "Sister properties 80–250 m apart stay separate: one supplier never maps two records to one building.",
    "A room name the grammar cannot fully read is never merged: it is flagged for mapping.",
  ], 0.5, 5.25, 4.25, 1.75, 11);
  shot(s, "same.png", 5.05, 1.5, 7.8, "why this is one hotel");
  shot(s, "room_top.png", 5.05, 4.05, 7.8, "rooms and offers", 2.85);
}

// ======================================================= 5. CONTENT & IMAGES
pres.addSection({ title: "Content" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Content" });
  s.addText("Content & images: the best of every supplier, none of the junk", { placeholder: "title" });
  sub(s, "For each hotel we build one golden record from every supplier's version, field by field, and keep the source of each field.");
  const g = shot(s, "gallery.png", 0.5, 1.45, 6.6, "golden gallery", 3.3);
  T(s, "After: one gallery, best copy of each photo, building first", { x: 0.5, y: 1.45 + g.h + 0.06, w: 6.6, h: 0.26, fontSize: 10.5, color: C.accent5, italic: true });
  const r = shot(s, "raw.png", 0.5, 5.15, 6.6, "what suppliers sent");
  T(s, "Before: what three suppliers sent for the same hotel (green = chosen, faded = duplicate copy, red = dropped)", { x: 0.5, y: 5.15 + r.h + 0.06, w: 6.6, h: 0.26, fontSize: 10.5, color: C.accent5, italic: true });
  const rows = [
    ["Images per hotel", "18.8", "9.2"], ["Duplicate copies", "9.3", "0.08"], ["Watermarked", "4.1", "0.7*"], ["“No image” tiles", "0.28", "0"],
    ["Hero is building or room", "90%", "99%"], ["Description claims a missing amenity", "6.4%", "1.7%"], ["Content completeness", "74%", "91%"],
  ];
  const tb = [[{ text: "Per hotel, 580 hotels", options: { bold: true, color: HEX.ink3, fontSize: 10.5 } }, { text: "All feeds", options: { bold: true, color: HEX.ink3, fontSize: 10.5, align: "right" } }, { text: "TrueShelf", options: { bold: true, color: HEX.ink3, fontSize: 10.5, align: "right" } }]]
    .concat(rows.map(([a, b, c]) => [{ text: a }, { text: b, options: { align: "right", fontFace: "Consolas" } }, { text: c, options: { align: "right", bold: true, color: HEX.good, fontFace: "Consolas" } }]));
  s.addTable(tb, { x: 7.45, y: 1.45, w: 5.38, colW: [3.08, 1.1, 1.2], fontSize: 12, fontFace: "Calibri", color: HEX.ink2, border: { type: "solid", color: HEX.line, pt: 0.75 }, rowH: 0.34, margin: [3, 6, 3, 6], objectName: "content results table" });
  T(s, "* only copy that exists anywhere; shown with a flag.", { x: 7.45, y: 4.22, w: 5.38, h: 0.24, fontSize: 10, color: C.accent5, italic: true });
  T(s, "0.993", { x: 7.45, y: 4.5, w: 2.55, h: 0.5, fontFace: "Cambria", fontSize: 24, bold: true, color: C.accent2 });
  T(s, "Photo de-duplication F1 from pixels (precision 1.000), matcher trained on other cities; 99.9% of real photos kept.", { x: 7.45, y: 4.98, w: 2.55, h: 0.95, fontSize: 11, color: C.text2 });
  T(s, "0.970", { x: 10.28, y: 4.5, w: 2.55, h: 0.5, fontFace: "Cambria", fontSize: 24, bold: true, color: C.accent2 });
  T(s, "Amenity F1 with truth discovery; union of suppliers 0.961, best single supplier 0.921. Learns who over-claims.", { x: 10.28, y: 4.98, w: 2.55, h: 0.95, fontSize: 11, color: C.text2 });
  T(s, "Photos are real pixels (procedurally drawn scenes) that each supplier resizes, re-compresses, crops, recolours or watermarks. Wrong-hotel photos are caught with precision 0.87 (recall 0.58: only when the photo is confirmed under its real hotel).",
    { x: 7.45, y: 6.05, w: 5.38, h: 0.85, fontSize: 10.5, italic: true, color: C.accent5 });
}

// ======================================================= 6. LIKE-FOR-LIKE & RELIABILITY
pres.addSection({ title: "Price" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Price" });
  s.addText("The true price: what an offer really costs the agent's client", { placeholder: "title" });
  sub(s, "Like-for-like turns meals, cancellation terms, payment terms and supplier reliability into rupees against one reference product.");
  const w = shot(s, "waterfall.png", 0.5, 1.5, 7.3, "like-for-like waterfall");
  T(s, "Example: Meridian's ₹37,280 breakfast offer is ₹33,487 like-for-like; Atlas's ₹35,250 offer is the better deal at ₹30,974.", { x: 0.5, y: 1.5 + w.h + 0.08, w: 7.3, h: 0.5, fontSize: 11.5, color: C.text2, italic: true });
  const l = shot(s, "ledger_c.png", 0.5, 3.5, 7.3, "supplier reliability ledger", 3.45);
  label(s, "Measured on multi-supplier rooms", 8.2, 1.5, 4.6);
  [["39%", "Dubai"], ["65%", "Bangkok"], ["25%", "Paris"]].forEach(([v, c], i) => {
    T(s, v, { x: 8.2 + i * 1.55, y: 1.85, w: 1.5, h: 0.55, fontFace: "Cambria", fontSize: 30, bold: true, color: C.accent1 });
    T(s, c, { x: 8.2 + i * 1.55, y: 2.42, w: 1.5, h: 0.3, fontSize: 12, color: C.text2 });
  });
  T(s, "of rooms where the cheapest headline is not the best like-for-like deal; average gap ₹1,129–1,373 per stay.", { x: 8.2, y: 2.8, w: 4.6, h: 0.6, fontSize: 12.5, color: C.text2 });
  label(s, "What goes into it", 8.2, 3.6, 4.6);
  bullets(s, [
    "Meals: value per person by star band, subtracted.",
    "Cancellation: chance of cancelling × money lost after the free-cancel date.",
    "Pay later: cash held until check-in, at the agent's cost of capital.",
    "Supplier risk: price jumps, confirmation failures and cancellations × handling and re-accommodation cost.",
    "Every rupee is a named assumption on the Assumptions screen; prices and ranks update live, in the browser and the API identically.",
  ], 8.2, 3.92, 4.6, 2.9, 12);
}

// ======================================================= 7. SIGHTSEEING
pres.addSection({ title: "Sightseeing" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Sightseeing" });
  s.addText("Sightseeing: same attraction is not the same product", { placeholder: "title" });
  sub(s, "Products are resolved to an attraction and broken into experience atoms; identical ones merge, different ones stay apart, then the city is ranked.");
  stat(s, "0.996", "Product matching F1 (184 products, 3 suppliers); attraction resolved correctly for 100%.", 0.5, 1.5, 2.9, C.accent2, 26);
  stat(s, "50 / 50", "missing durations filled correctly from other suppliers selling the identical product.", 3.6, 1.5, 2.9, C.accent2, 26);
  label(s, "Experience atoms", 0.5, 2.85, 6.0);
  T(s, "Access (general, skip-the-line, prime slot, premium) · transfer (none, shared, private) · meal · guide · private or shared group · free cancellation · duration. Inclusions are valued in rupees, so ticket-only and ticket-plus-transfer compare honestly.",
    { x: 0.5, y: 3.15, w: 6.0, h: 0.95, fontSize: 12, color: C.text2 });
  label(s, "First screen of 10, averaged over 3 cities", 0.5, 4.25, 6.0);
  const tb = [[{ text: "", options: {} }, { text: "TrueShelf", options: { bold: true, align: "right", color: HEX.ink3 } }, { text: "Raw list, cheapest first", options: { bold: true, align: "right", color: HEX.ink3 } }],
    [{ text: "Different attractions (of 5)" }, { text: "5.0", options: { align: "right", bold: true, color: HEX.good, fontFace: "Consolas" } }, { text: "2.7", options: { align: "right", fontFace: "Consolas" } }],
    [{ text: "Same product listed twice" }, { text: "0", options: { align: "right", bold: true, color: HEX.good, fontFace: "Consolas" } }, { text: "3.3", options: { align: "right", fontFace: "Consolas" } }],
    [{ text: "Expected failed bookings / 100" }, { text: "2.42", options: { align: "right", bold: true, color: HEX.good, fontFace: "Consolas" } }, { text: "4.08", options: { align: "right", fontFace: "Consolas" } }]];
  s.addTable(tb, { x: 0.5, y: 4.58, w: 6.0, colW: [2.9, 1.3, 1.8], fontSize: 12, fontFace: "Calibri", color: HEX.ink2, border: { type: "solid", color: HEX.line, pt: 0.75 }, rowH: 0.34, margin: [3, 6, 3, 6], objectName: "sightseeing first screen table" });
  T(s, "Failures scored with each supplier's hidden true failure rate. Honest limit: in Paris one supplier has only 60 past bookings, so its estimate sits near the city average and it ranks slightly too high (2.02 vs 1.74 for a merged cheapest-first list); more bookings correct it automatically.",
    { x: 0.5, y: 6.0, w: 6.0, h: 0.9, fontSize: 10.5, italic: true, color: C.accent5 });
  const ssr = shot(s, "ss_ranked_top.png", 6.8, 1.5, 6.05, "ranked sightseeing", 5.2);
  T(s, "Ranked first screen for Dubai: best offer per product, like-for-like price, and why each one is here.", { x: 6.8, y: 1.5 + ssr.h + 0.08, w: 6.05, h: 0.3, fontSize: 10.5, italic: true, color: C.accent5 });
}

// ======================================================= 8. RANKING & CONVERSION
pres.addSection({ title: "Ranking" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ranking" });
  s.addText("ShelfRank: ranking agents can trust and TBO can steer", { placeholder: "title" });
  sub(s, "One explainable score for hotels and experiences; every weight is configuration a commercial team can change, with the effect visible at once.");
  const parts = [["Value", "0.42", "best like-for-like deal vs comparable hotels / the attraction's usual cost", "1D4E89"],
    ["Quality", "0.22", "stars, guest score, and content completeness of the golden record", "6D4FA0"],
    ["TBO margin", "0.18", "gross profit × probability the booking succeeds", "A86A10"],
    ["Supplier trust", "0.18", "reliability of the winning supplier, from the ledger", "0F7A63"]];
  parts.forEach(([n, w, d, col], i) => {
    const y = 1.5 + i * 0.86;
    T(s, n, { x: 0.5, y: y + 0.02, w: 1.6, h: 0.3, fontSize: 13, bold: true });
    T(s, w, { x: 0.5, y: y + 0.32, w: 1.6, h: 0.3, fontSize: 12, fontFace: "Consolas", color: C.text2 });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 2.1, y: y + 0.04, w: 0.1 + 6.5 * parseFloat(w), h: 0.26, rectRadius: 0.05, fill: { color: col }, line: { color: col }, objectName: "weight bar " + n });
    T(s, d, { x: 2.1, y: y + 0.36, w: 4.3, h: 0.3, fontSize: 11, color: C.text2 });
  });
  card(s, 0.5, 5.0, 5.9, 1.85, HEX.paper, "guardrails");
  label(s, "Guardrails", 0.7, 5.15, 5.5);
  bullets(s, [
    "Diversity: the first screen is not ten near-identical hotels in one street, or one attraction five times.",
    "Platinum and other commercial lifts are a setting, capped (3 places) and shown on the card.",
    "No clone-stacking: one card per real hotel means a supplier cannot buy shelf space with duplicates.",
  ], 0.7, 5.45, 5.5, 1.4, 11.5);
  shot(s, "assume_c.png", 6.75, 1.5, 6.1, "assumptions and live what-if");
  label(s, "Why this should lift conversion (to be proven in a pilot)", 6.75, 4.0, 6.1);
  const chain = [["Fewer cards, real choices", "3 supplier records → 1 hotel; 18.8 → 9.2 images; no repeated tickets."],
    ["Price that holds", "The best deal after terms shows first: fewer cancellations and disputes."],
    ["Bookings that confirm", "Reliable suppliers lead: first-screen sightseeing failures 4.08 → 2.42 per 100."],
    ["Content agents can sell", "Golden record 91% complete; false amenity claims in descriptions 6.4% → 1.7%."]];
  chain.forEach(([h, d], i) => {
    const y = 4.35 + i * 0.63;
    s.addShape(pres.shapes.OVAL, { x: 6.75, y: y + 0.06, w: 0.3, h: 0.3, fill: { color: HEX.accent }, line: { color: HEX.accent }, objectName: "chain dot " + (i + 1) });
    T(s, String(i + 1), { x: 6.75, y: y + 0.1, w: 0.3, h: 0.22, fontSize: 11, bold: true, color: C.background1, align: "center" });
    T(s, h, { x: 7.17, y: y + 0.02, w: 5.7, h: 0.26, fontSize: 12.5, bold: true });
    T(s, d, { x: 7.17, y: y + 0.28, w: 5.7, h: 0.3, fontSize: 11, color: C.text2 });
  });
}

// ======================================================= 9. PROOF & ENGINEERING
pres.addSection({ title: "Proof" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Proof" });
  s.addText("Built to be checked, not believed", { placeholder: "title" });
  sub(s, "Open code, automated tests on every push, held-out numbers, and a proof page that re-runs our evaluation inside the judge's browser.");
  const k = [["64", "automated tests: units, held-out quality bars, determinism, API, security headers, browser = Python to the rupee"],
    ["~55 s", "end to end on one CPU: 1,657 hotel records, 6,230 room records, 10,880 supplier images, 184 experiences"],
    ["0 high-risk", "OWASP ZAP findings on the API and UI (free scan in CI); strict security headers, self-hosted fonts"],
    ["13", "REST endpoints: search, hotel shelf and content, sightseeing, match, like-for-like, review desk, amenity mapping, ledger"]];
  k.forEach(([b, t], i) => {
    const x = 0.5 + (i % 2) * 3.15, y = 1.5 + Math.floor(i / 2) * 1.45;
    card(s, x, y, 3.0, 1.3, HEX.white, "proof card " + (i + 1));
    T(s, b, { x: x + 0.18, y: y + 0.12, w: 2.7, h: 0.5, fontFace: "Cambria", fontSize: 24, bold: true, color: C.accent1 });
    T(s, t, { x: x + 0.18, y: y + 0.6, w: 2.7, h: 0.66, fontSize: 10.5, color: C.text2 });
  });
  label(s, "Stack", 0.5, 4.5, 6.2);
  T(s, "Python · scikit-learn (calibrated gradient boosting) · SciPy (Bayesian shrinkage, DCT image hash) · RapidFuzz · Pillow + NumPy (image fingerprints) · FastAPI · plain JavaScript UI with the pricing and ranking engine re-implemented for live what-ifs · Pyodide (Python in the browser) · GitHub Actions · Docker.",
    { x: 0.5, y: 4.8, w: 6.2, h: 0.95, fontSize: 11.5, color: C.text2 });
  label(s, "Honest limits", 0.5, 5.85, 6.2, C.accent6);
  T(s, "Synthetic data with realistic failure modes, not TBO feeds. Rupee values are stated assumptions to be replaced by TBO's booking data. Conversion uplift needs a live A/B test (slide 10). Paris sightseeing ranking is limited by thin supplier history.",
    { x: 0.5, y: 6.13, w: 6.2, h: 0.8, fontSize: 11, color: C.text2 });
  const ev = shot(s, "evidence_c.png", 7.0, 1.5, 5.85, "evidence screen");
  T(s, "Evidence screen in the prototype: every number is recomputed by the pipeline on each build.", { x: 7.0, y: 1.5 + ev.h + 0.06, w: 5.85, h: 0.28, fontSize: 10.5, italic: true, color: C.accent5 });
  const ph1 = shot(s, "phone_list.png", 7.0, 4.45, 1.1, "phone: hotel shelf", 2.45);
  shot(s, "phone_c.png", 7.0 + ph1.w + 0.2, 4.45, 1.1, "phone: content view", 2.45);
  T(s, [{ text: "Works on a phone", options: { bold: true, breakLine: true } }, { text: "Every screen checked at 320, 390, 412 and 768 px with no sideways scrolling, so a judge can scan the QR and use it." }],
    { x: 9.75, y: 4.6, w: 3.1, h: 1.4, fontSize: 11.5, color: C.text2 });
}

// ======================================================= 10. ALIGNMENT, PILOT, CLOSE
pres.addSection({ title: "Close" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Close" });
  s.addImage({ path: "logo.png", x: 0.6, y: 0.45, w: 0.5, h: 0.42, objectName: "logo" });
  T(s, "Every line of the brief, built. Next: prove it on TBO's own data.", { x: 1.25, y: 0.45, w: 11.5, h: 0.5, fontFace: "Cambria", fontSize: 26, bold: true, color: C.background1 });
  const rows = [
    ["Sightseeing", "Find duplicate / equivalent experiences", "Attraction + atoms · F1 0.996"],
    ["", "Keep differences: inclusions, duration, access, cancel", "Atoms + chips · durations 50/50"],
    ["", "Rank the sightseeing listing page", "5.0 vs 2.7 attractions on screen 1"],
    ["Hotels", "Consolidate duplicate hotel listings", "F1 0.996 · 0.04% to review"],
    ["", "Map equivalent room types", "Room grammar · F1 0.996"],
    ["", "Enrich property content and images", "Photo de-dup 0.993 · 91% complete"],
    ["", "Compare on price, availability, terms, reliability", "Like-for-like + reliability ledger"],
    ["", "Rank the hotel listing page", "ShelfRank · diversity · capped lift"],
  ];
  const head = [{ text: "", options: {} }, { text: "Brief asks for", options: { bold: true, color: "A9B3BA" } }, { text: "Built and measured", options: { bold: true, color: "A9B3BA" } }];
  s.addTable([head].concat(rows.map(([a, b, c]) => [{ text: a, options: { bold: true, color: "E8633A" } }, { text: b, options: { color: "E6E1D6" } }, { text: "✓  " + c, options: { color: "9ED8C5" } }])),
    { x: 0.6, y: 1.2, w: 8.1, colW: [1.2, 3.85, 3.05], fontSize: 11, fontFace: "Calibri", border: { type: "solid", color: "2E4252", pt: 0.75 }, fill: { color: "18293A" }, rowH: 0.3, margin: [2, 6, 2, 6], objectName: "brief coverage table" });
  T(s, "Availability: only live-bookable offers are shown, and confirmation failures (stock that was not really there) are priced into like-for-like per supplier.",
    { x: 0.6, y: 4.2, w: 8.1, h: 0.45, fontSize: 10.5, italic: true, color: "A9B3BA" });
  label(s, "8-week pilot we propose", 0.6, 4.85, 8.0, "E8633A");
  const steps = [["Wk 1–2", "Shadow mode on one city's real feeds: matching and room maps, reviewed on the desk"], ["Wk 3–4", "Replace assumptions with TBO's booking data; calibrate the reliability ledger"],
    ["Wk 5–8", "A/B on 10% of searches: search-to-book conversion, cancellations, failed confirmations, gross profit per search"]];
  steps.forEach(([w, t], i) => {
    const x = 0.6 + i * 2.72;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 5.2, w: 2.55, h: 1.5, rectRadius: 0.08, fill: { color: "24394A" }, line: { color: "2E4252", width: 0.75 }, objectName: "pilot step " + (i + 1) });
    T(s, w, { x: x + 0.15, y: 5.3, w: 2.3, h: 0.3, fontSize: 13, bold: true, color: C.background1 });
    T(s, t, { x: x + 0.15, y: 5.62, w: 2.3, h: 1.0, fontSize: 11, color: "C9D1D6" });
  });
  s.addImage({ path: "qr.png", x: 9.45, y: 1.2, w: 2.3, h: 2.3, objectName: "QR code", altText: "QR code: raktimchandra.github.io/trueshelf" });
  T(s, "Don't trust the slides. Run them.", { x: 9.1, y: 3.65, w: 3.75, h: 0.35, fontSize: 15, bold: true, color: "E8633A" });
  T(s, "The proof page re-runs our held-out evaluation in your browser, and links the live prototype, the explainer video, the code and all 64 tests.",
    { x: 9.1, y: 4.02, w: 3.75, h: 1.0, fontSize: 12, color: "E6E1D6" });
  T(s, [
    { text: "raktimchandra.github.io/trueshelf", options: { breakLine: true } },
    { text: "github.com/RaktimChandra/trueshelf" },
  ], { x: 9.1, y: 5.1, w: 3.9, h: 0.55, fontSize: 11, fontFace: "Consolas", color: "C9D1D6" });
  T(s, [
    { text: "Thank you", options: { bold: true, color: C.background1, fontFace: "Cambria", fontSize: 22, breakLine: true } },
    { text: "Team vortexxx · Raktim Chandra · raktimchandra26@gmail.com", options: { color: "A9B3BA", fontSize: 11 } },
  ], { x: 9.1, y: 5.85, w: 3.9, h: 0.95 });
}

(async () => {
  await pres.writeFile({ fileName: "TrueShelf_vortexxx_VoyageHack4_Round2.pptx" });
  await applyTheme("TrueShelf_vortexxx_VoyageHack4_Round2.pptx", THEME);
  console.log("ok");
})();
